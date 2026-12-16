"""Device profiles: the computers a signed-in user has saved."""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from forms import DeviceForm
from models import Device, SessionDevice
from services import device_service

devices_bp = Blueprint("devices", __name__, url_prefix="/dashboard/devices")

MAX_DEVICES = 10  # per user: plenty for a student, and stops a form being used to fill the database


def _own_or_404(device_id):
    device = device_service.get_owned(device_id, current_user.id)
    if device is None:
        abort(404)
    return device


def _commit_or_flash(message):
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Could not save device changes")
        flash("We couldn't save that device right now. Please try again.", "error")
        return False
    flash(message, "ok")
    return True


def _save(device, form):
    device.name = form.name.data.strip()
    device.device_type = form.device_type.data
    device.brand = (form.brand.data or "").strip() or None
    device.model = (form.model.data or "").strip() or None
    device.os = form.os.data
    device.notes = (form.notes.data or "").strip() or None
    device.source = device.source or "manual"
    make_default = bool(form.is_default.data)
    if make_default:
        others = Device.query.filter_by(user_id=device.user_id)
        if device.id is not None:
            others = others.filter(Device.id != device.id)
        others.update({"is_default": False}, synchronize_session=False)
    device.is_default = make_default


@devices_bp.route("")
@login_required
def list_devices():
    return render_template(
        "dashboard/devices.html", devices=device_service.list_for(current_user.id), limit=MAX_DEVICES,
    )


@devices_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if Device.query.filter_by(user_id=current_user.id).count() >= MAX_DEVICES:
        flash(f"You can save up to {MAX_DEVICES} devices. Delete one to add another.", "error")
        return redirect(url_for("devices.list_devices"))
    form = DeviceForm()
    if form.validate_on_submit():
        device = Device(user_id=current_user.id)
        _save(device, form)
        db.session.add(device)
        if not _commit_or_flash(f"Saved {device.name}."):
            return redirect(url_for("devices.list_devices"))
        return redirect(url_for("devices.list_devices"))
    return render_template("dashboard/add_device.html", form=form, device=None)


@devices_bp.route("/<int:device_id>/edit", methods=["GET", "POST"])
@login_required
def edit(device_id):
    device = _own_or_404(device_id)
    form = DeviceForm(obj=device)
    if form.validate_on_submit():
        _save(device, form)
        if not _commit_or_flash(f"Updated {device.name}."):
            return redirect(url_for("devices.list_devices"))
        return redirect(url_for("devices.list_devices"))
    return render_template("dashboard/add_device.html", form=form, device=device)


@devices_bp.route("/<int:device_id>/default", methods=["POST"])
@login_required
def make_default(device_id):
    device = _own_or_404(device_id)
    name = device.name
    if device_service.make_default(device) is None:
        flash("We couldn't update the default device right now. Please try again.", "error")
        return redirect(url_for("devices.list_devices"))
    flash(f"{name} is now your default device.", "ok")
    return redirect(url_for("devices.list_devices"))


@devices_bp.route("/<int:device_id>/delete", methods=["POST"])
@login_required
def delete(device_id):
    device = _own_or_404(device_id)
    name = device.name
    was_default = bool(device.is_default)
    user_id = device.user_id
    # Old reports keep their own copy of the device facts, so only the link is cleared.
    SessionDevice.query.filter_by(device_id=device.id).update({"device_id": None})
    db.session.delete(device)
    if not _commit_or_flash(f"Deleted {name}. Reports you already made keep their device details."):
        return redirect(url_for("devices.list_devices"))
    if was_default:
        remaining = Device.query.filter_by(user_id=user_id).order_by(
            Device.use_count.desc(), Device.name.asc()
        ).first()
        if remaining is not None:
            remaining.is_default = True
            try:
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
    return redirect(url_for("devices.list_devices"))

import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./shell.css";

const root = document.getElementById("react-shell");
const propsNode = document.getElementById("app-shell-props");
const props = propsNode ? JSON.parse(propsNode.textContent || "{}") : {};
const urls = props.urls || {};

function AppShell() {
  const [open, setOpen] = useState(false);
  const labels = props.labels || {};
  const chats = Array.isArray(props.chats) ? props.chats : [];
  const endpoint = props.endpoint || "";
  const links = [
    { label: labels.checkError || "Check an error", href: urls.checkError || "/troubleshoot/screenshot", icon: "bi-bug", active: endpoint === "ai.screenshot" },
    ...(props.authenticated ? [
      { label: labels.devices || "My devices", href: urls.devices || "/dashboard/devices", icon: "bi-pc-display", active: endpoint.startsWith("devices.") },
      { label: labels.history || "History", href: urls.history || "/dashboard/history", icon: "bi-clock-history", active: endpoint.startsWith("history.") },
      { label: labels.learn || "Learn", href: urls.learn || "/learn", icon: "bi-lightbulb", active: endpoint === "home.learn" },
    ] : []),
  ];

  if (props.admin) links.push({ label: labels.admin || "Admin", href: urls.admin || "/admin", icon: "bi-shield-lock", active: endpoint.startsWith("admin.") });

  useEffect(() => {
    document.body.classList.toggle("menu-open", open);
    return () => document.body.classList.remove("menu-open");
  }, [open]);

  useEffect(() => {
    const closeOnEscape = (event) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, []);

  return (
    <>
      <header className="app-mobilebar">
        <button className="app-menu-button" type="button" aria-label={open ? labels.closeMenu || "Close menu" : labels.openMenu || "Open menu"} aria-expanded={open} aria-controls="primary-navigation" onClick={() => setOpen(!open)}>
          <i className={"bi " + (open ? "bi-x-lg" : "bi-list")} aria-hidden="true" />
        </button>
        <a className="app-brand app-brand-mobile" href={urls.home || "/"}>alal<span>AI</span></a>
        {props.authenticated && <span className="app-mobile-user" aria-label={props.name}>{(props.name || "U").slice(0, 1).toUpperCase()}</span>}
      </header>
      {open && <button className="app-drawer-backdrop" type="button" aria-label={labels.closeMenu || "Close menu"} onClick={() => setOpen(false)} />}
      <aside id="primary-navigation" className={"app-sidebar" + (open ? " is-open" : "")} aria-label={labels.primaryNavigation || "Primary navigation"}>
        <a className="app-brand" href={urls.home || "/"} aria-label="alalAI home">alal<span>AI</span></a>
        <a className="app-new-chat" href={urls.home || "/"} onClick={() => setOpen(false)}>
          <i className="bi bi-plus-lg" aria-hidden="true" />{labels.newChat || "New chat"}
        </a>
        <div className="app-sidebar-section">
          <p className="app-section-label">{labels.workspace || "Workspace"}</p>
          <nav className="app-main-nav">
            {links.map((link) => (
              <a href={link.href} key={link.href} className={link.active ? "is-active" : undefined} aria-current={link.active ? "page" : undefined} onClick={() => setOpen(false)}>
                <i className={"bi " + link.icon} aria-hidden="true" />{link.label}
              </a>
            ))}
          </nav>
        </div>
        {props.authenticated && (
          <section className="app-recent-chats" aria-label={labels.recentChats || "Recent chats"}>
            <p className="app-section-label">{labels.recentChats || "Recent chats"}</p>
            <div className="app-chat-list">
              {chats.length ? chats.map((chat) => (
                <a href={"/dashboard/session/" + chat.id + "/conversation"} key={chat.id} title={chat.title} onClick={() => setOpen(false)}>
                  <span>{chat.title}</span><small>{chat.date}</small>
                </a>
              )) : <p className="app-empty-chats">{labels.noChats || "Your saved chats will appear here."}</p>}
            </div>
          </section>
        )}
        <div className="app-account">
          {props.authenticated ? (
            <>
              <a className="app-account-profile" href={urls.password || "/account/password"}>
                <span className="app-avatar">{(props.name || "U").slice(0, 1).toUpperCase()}</span>
                <span className="app-account-name">{props.name || labels.account || "Account"}<small>{labels.account || "Account settings"}</small></span>
              </a>
              <form method="post" action={urls.logout || "/logout"}>
                <input type="hidden" name="csrf_token" value={props.csrfToken || ""} />
                <button type="submit" className="app-logout">{labels.logOut || "Log out"}</button>
              </form>
            </>
          ) : (
            <div className="app-auth-actions">
              <a href={urls.register || "/register"}><i className="bi bi-person-plus" aria-hidden="true"></i>{labels.signUp || "Create account"}</a>
              <a href={urls.login || "/login"}><i className="bi bi-box-arrow-in-right" aria-hidden="true"></i>{labels.logIn || "Log in"}</a>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}

if (root) createRoot(root).render(<AppShell />);

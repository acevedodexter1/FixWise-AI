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
  const isAdmin = Boolean(props.admin);

  // Admins get the control panel. Regular users get the troubleshooting tools.
  const adminLinks = [
    { label: labels.adminOverview || "Overview", href: urls.admin || "/admin", icon: "bi-speedometer2", active: endpoint === "admin.dashboard" },
    { label: labels.adminUsers || "Users", href: urls.adminUsers || "/admin/users", icon: "bi-people", active: endpoint === "admin.users" },
    { label: labels.adminSessions || "Sessions", href: urls.adminSessions || "/admin/sessions", icon: "bi-chat-square-text", active: endpoint === "admin.sessions" },
    { label: labels.adminKnowledge || "Knowledge base", href: urls.adminKnowledge || "/admin/knowledge", icon: "bi-journal-bookmark", active: ["admin.knowledge", "admin.decision_tree", "admin.error_cases"].includes(endpoint) },
    { label: labels.adminFiles || "Edit files", href: urls.adminFiles || "/admin/knowledge/files", icon: "bi-file-earmark-code", active: ["admin.knowledge_files", "admin.knowledge_editor"].includes(endpoint) },
    { label: labels.adminAi || "AI settings", href: urls.adminAi || "/admin/ai", icon: "bi-cpu", active: endpoint === "admin.ai_settings" },
    { label: labels.adminAudit || "Audit log", href: urls.adminAudit || "/admin/audit", icon: "bi-clipboard-data", active: endpoint === "admin.audit" },
  ];

  const userLinks = [
    { label: labels.checkError || "Check an error", href: urls.checkError || "/troubleshoot/screenshot", icon: "bi-bug", active: endpoint === "ai.screenshot" },
    ...(props.authenticated ? [
      { label: labels.devices || "My devices", href: urls.devices || "/dashboard/devices", icon: "bi-pc-display", active: endpoint.startsWith("devices.") },
      { label: labels.history || "History", href: urls.history || "/dashboard/history", icon: "bi-clock-history", active: endpoint.startsWith("history.") },
      { label: labels.learn || "Learn", href: urls.learn || "/learn", icon: "bi-lightbulb", active: endpoint === "home.learn" },
    ] : []),
  ];

  const links = isAdmin ? adminLinks : userLinks;
  const brandHref = isAdmin ? urls.admin || "/admin" : urls.home || "/";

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

  // Guests get a focused sign-in / registration page with no workspace chrome.
  if (!props.authenticated) return null;

  return (
    <>
      <header className="app-mobilebar">
        <button className="app-menu-button" type="button" aria-label={open ? labels.closeMenu || "Close menu" : labels.openMenu || "Open menu"} aria-expanded={open} aria-controls="primary-navigation" onClick={() => setOpen(!open)}>
          <i className={"bi " + (open ? "bi-x-lg" : "bi-list")} aria-hidden="true" />
        </button>
        <a className="app-brand app-brand-mobile" href={brandHref}>alal<span>AI</span></a>
        {props.authenticated && <span className="app-mobile-user" aria-label={props.name}>{(props.name || "U").slice(0, 1).toUpperCase()}</span>}
      </header>
      {open && <button className="app-drawer-backdrop" type="button" aria-label={labels.closeMenu || "Close menu"} onClick={() => setOpen(false)} />}
      <aside id="primary-navigation" className={"app-sidebar" + (isAdmin ? " app-sidebar-admin" : "") + (open ? " is-open" : "")} aria-label={labels.primaryNavigation || "Primary navigation"}>
        <a className="app-brand" href={brandHref} aria-label="alalAI home">alal<span>AI</span></a>
        {isAdmin ? (
          <div className="app-admin-badge"><i className="bi bi-shield-lock" aria-hidden="true" />{labels.adminConsole || "Admin console"}</div>
        ) : (
          <a className="app-new-chat" href={urls.home || "/"} onClick={() => setOpen(false)}>
            <i className="bi bi-plus-lg" aria-hidden="true" />{labels.newChat || "New chat"}
          </a>
        )}
        <div className="app-sidebar-section">
          <p className="app-section-label">{isAdmin ? labels.adminSection || "Administration" : labels.workspace || "Workspace"}</p>
          <nav className="app-main-nav">
            {links.map((link) => (
              <a href={link.href} key={link.href} className={link.active ? "is-active" : undefined} aria-current={link.active ? "page" : undefined} onClick={() => setOpen(false)}>
                <i className={"bi " + link.icon} aria-hidden="true" />{link.label}
              </a>
            ))}
          </nav>
          {isAdmin && (
            <a className="app-admin-switch" href={urls.home || "/"} onClick={() => setOpen(false)}>
              <i className="bi bi-box-arrow-up-right" aria-hidden="true" />{labels.viewUserSite || "View user site"}
            </a>
          )}
        </div>
        {props.authenticated && !isAdmin && (
          <section className="app-recent-chats" aria-label={labels.recentChats || "Recent chats"}>
            <p className="app-section-label">{labels.recentChats || "Recent chats"}</p>
            <div className="app-chat-list">
              {chats.length ? chats.map((chat) => (
                <a href={chat.url || ("/dashboard/session/" + chat.id + "/conversation")} key={chat.id} title={chat.title} onClick={() => setOpen(false)}>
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
                <span className="app-account-name">{props.name || labels.account || "Account"}<small>{isAdmin ? (labels.adminAccount || "Administrator") : (labels.account || "Account settings")}</small></span>
              </a>
              <form method="post" action={urls.logout || "/logout"}>
                <input type="hidden" name="csrf_token" value={props.csrfToken || ""} />
                <button type="submit" className="app-logout"><i className="bi bi-box-arrow-right" aria-hidden="true" />{labels.logOut || "Log out"}</button>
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

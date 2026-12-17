import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { createRoot } from "react-dom/client";
import { ApiError, apiRequest, postForm } from "./api";
import "./shell.css";

const root = document.getElementById("react-shell");
const propsNode = document.getElementById("app-shell-props");
const props = propsNode ? JSON.parse(propsNode.textContent || "{}") : {};
const urls = props.urls || {};

function readDocumentTheme() {
  return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
}

function useTheme() {
  const [theme, setTheme] = useState(readDocumentTheme);
  useEffect(() => {
    const sync = () => setTheme(readDocumentTheme());
    window.addEventListener("alalai-theme-change", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("alalai-theme-change", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const toggle = () => {
    if (window.alalAITheme?.toggle) window.alalAITheme.toggle();
  };
  return [theme, toggle];
}

function ThemeToggle({ className = "" }) {
  const [theme, toggle] = useTheme();
  const dark = theme === "dark";
  const label = dark ? "Light mode" : "Dark mode";
  const shortLabel = dark ? "Light" : "Dark";
  return (
    <button
      type="button"
      className={"theme-toggle" + (className ? " " + className : "") + (dark ? " is-dark" : "")}
      data-theme-toggle
      aria-label={label}
      aria-pressed={dark}
      title={dark ? "Switch to light mode" : "Switch to dark mode"}
      onClick={(event) => {
        event.preventDefault();
        toggle();
      }}
    >
      <i className="bi bi-moon-stars theme-toggle-icon theme-toggle-moon" aria-hidden="true" />
      <i className="bi bi-sun theme-toggle-icon theme-toggle-sun" aria-hidden="true" />
      <span className="theme-toggle-label theme-toggle-label-full">{label}</span>
      <span className="theme-toggle-label theme-toggle-label-short" aria-hidden="true">{shortLabel}</span>
    </button>
  );
}

function groupChatsByDate(chats) {
  const labels = ["Today", "Yesterday", "Previous 7 Days", "Older"];
  const groups = new Map(labels.map((label) => [label, []]));
  const today = new Date();
  const todayNumber = Math.floor(Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()) / 86400000);
  const sorted = [...chats].sort((a, b) => new Date(b.createdAt || 0) - new Date(a.createdAt || 0));

  sorted.forEach((chat) => {
    const date = new Date(chat.createdAt);
    const dayNumber = Number.isNaN(date.getTime())
      ? null
      : Math.floor(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000);
    const daysAgo = dayNumber === null ? null : todayNumber - dayNumber;
    const label = daysAgo === 0
      ? "Today"
      : daysAgo === 1
        ? "Yesterday"
        : daysAgo !== null && daysAgo > 1 && daysAgo <= 7
          ? "Previous 7 Days"
          : "Older";
    groups.get(label).push(chat);
  });

  return labels.map((label) => ({ label, chats: groups.get(label) })).filter((group) => group.chats.length);
}

function AppShell() {
  const [open, setOpen] = useState(false);
  const labels = props.labels || {};
  const [chats, setChats] = useState(Array.isArray(props.chats) ? props.chats : []);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState("");
  const [chatMenu, setChatMenu] = useState(null);
  const [editingChatId, setEditingChatId] = useState(null);
  const [editingTitle, setEditingTitle] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [pendingChatId, setPendingChatId] = useState(null);
  const [chatNotice, setChatNotice] = useState(null);
  const [collapsed, setCollapsed] = useState(false);
  const [accountMenuOpen, setAccountMenuOpen] = useState(false);
  const chatMenuRef = useRef(null);
  const chatMenuTriggerRef = useRef(null);
  const deleteDialogRef = useRef(null);
  const accountMenuRef = useRef(null);
  const accountMenuTriggerRef = useRef(null);
  const searchRequestRef = useRef(0);
  const endpoint = props.endpoint || "";
  const isAdmin = Boolean(props.admin);

  const adminLinks = [
    { label: labels.adminOverview || "Overview", href: urls.admin || "/admin", icon: "bi-speedometer2", active: endpoint === "admin.dashboard" },
    { label: labels.adminUsers || "Users", href: urls.adminUsers || "/admin/users", icon: "bi-people", active: endpoint === "admin.users" },
    { label: labels.adminSessions || "Sessions", href: urls.adminSessions || "/admin/sessions", icon: "bi-chat-square-text", active: endpoint === "admin.sessions" },
    { label: labels.adminFeedback || "Feedback", href: urls.adminFeedback || "/admin/feedback", icon: "bi-chat-square-heart", active: endpoint === "admin.feedback_page" },
    { label: labels.adminKnowledge || "Knowledge base", href: urls.adminKnowledge || "/admin/knowledge", icon: "bi-journal-bookmark", active: ["admin.knowledge", "admin.decision_tree", "admin.error_cases"].includes(endpoint) },
    { label: labels.adminFiles || "Edit files", href: urls.adminFiles || "/admin/knowledge/files", icon: "bi-file-earmark-code", active: ["admin.knowledge_files", "admin.knowledge_editor"].includes(endpoint) },
    { label: labels.adminAi || "AI settings", href: urls.adminAi || "/admin/ai", icon: "bi-cpu", active: endpoint === "admin.ai_settings" },
    { label: labels.adminAudit || "Audit log", href: urls.adminAudit || "/admin/audit", icon: "bi-clipboard-data", active: endpoint === "admin.audit" },
  ];

  const userLinks = props.authenticated ? [
    { label: labels.devices || "My devices", href: urls.devices || "/dashboard/devices", icon: "bi-pc-display", active: endpoint.startsWith("devices.") },
    { label: labels.learn || "Learn", href: urls.learn || "/learn", icon: "bi-lightbulb", active: endpoint === "home.learn" },
  ] : [];

  const links = isAdmin ? adminLinks : userLinks;
  const brandHref = isAdmin ? urls.admin || "/admin" : urls.home || "/";

  useEffect(() => {
    document.body.classList.toggle("menu-open", open);
    return () => document.body.classList.remove("menu-open");
  }, [open]);

  useEffect(() => {
    document.body.classList.toggle("sidebar-collapsed", collapsed);
    return () => document.body.classList.remove("sidebar-collapsed");
  }, [collapsed]);

  useEffect(() => {
    const query = searchQuery.trim();
    const requestId = ++searchRequestRef.current;
    if (!searchOpen || !query) {
      setSearchResults(null);
      setSearchLoading(false);
      setSearchError("");
      return undefined;
    }

    setSearchLoading(true);
    setSearchError("");
    const timeout = window.setTimeout(async () => {
      try {
        const path = urls.searchSessions || "/dashboard/sessions/search";
        const { payload } = await apiRequest(path + "?q=" + encodeURIComponent(query));
        if (requestId !== searchRequestRef.current) return;
        if (!payload || !Array.isArray(payload.chats)) {
          throw new ApiError("The server returned invalid search results.");
        }
        const activeId = Number(props.activeSessionId);
        setSearchResults(payload.chats.map((chat) => ({
          ...chat,
          active: Number(chat.id) === activeId,
        })));
      } catch (error) {
        if (requestId !== searchRequestRef.current) return;
        setSearchResults([]);
        setSearchError(error instanceof ApiError ? error.message : "Could not search conversations.");
      } finally {
        if (requestId === searchRequestRef.current) setSearchLoading(false);
      }
    }, 180);
    return () => window.clearTimeout(timeout);
  }, [searchQuery, searchOpen]);

  useEffect(() => {
    const closeOnEscape = (event) => {
      if (event.key === "Escape") {
        setOpen(false);
        if (chatMenu) chatMenuTriggerRef.current?.focus();
        setChatMenu(null);
        setConfirmDelete(null);
        setEditingChatId(null);
        if (accountMenuOpen) {
          setAccountMenuOpen(false);
          accountMenuTriggerRef.current?.focus();
        }
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [chatMenu, accountMenuOpen]);

  useEffect(() => {
    if (!accountMenuOpen) return undefined;
    const closeOnOutsideClick = (event) => {
      if (!(event.target instanceof Element)) return;
      if (event.target.closest(".app-account-menu, .app-account-menu-toggle")) return;
      setAccountMenuOpen(false);
    };
    document.addEventListener("pointerdown", closeOnOutsideClick);
    return () => document.removeEventListener("pointerdown", closeOnOutsideClick);
  }, [accountMenuOpen]);

  useEffect(() => {
    if (accountMenuOpen) accountMenuRef.current?.querySelector('[role="menuitem"]')?.focus();
  }, [accountMenuOpen]);

  const handleAccountMenuKeyDown = (event) => {
    const items = Array.from(accountMenuRef.current?.querySelectorAll('[role="menuitem"]') || []);
    if (!items.length) return;
    const index = items.indexOf(document.activeElement);
    if (event.key === "ArrowDown") {
      event.preventDefault();
      items[(index + 1) % items.length].focus();
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      items[(index - 1 + items.length) % items.length].focus();
    } else if (event.key === "Home") {
      event.preventDefault();
      items[0].focus();
    } else if (event.key === "End") {
      event.preventDefault();
      items[items.length - 1].focus();
    }
  };

  useEffect(() => {
    if (!chatMenu) return undefined;
    const closeOnOutsideClick = (event) => {
      if (!(event.target instanceof Element)) return;
      if (event.target.closest(".app-chat-menu, .app-chat-menu-trigger")) return;
      setChatMenu(null);
    };
    document.addEventListener("pointerdown", closeOnOutsideClick);
    return () => document.removeEventListener("pointerdown", closeOnOutsideClick);
  }, [chatMenu]);

  useEffect(() => {
    if (chatMenu) chatMenuRef.current?.querySelector("button")?.focus();
  }, [chatMenu]);

  useEffect(() => {
    if (confirmDelete) deleteDialogRef.current?.focus();
  }, [confirmDelete]);

  const updateChatLists = (update) => {
    setChats(update);
    setSearchResults((items) => items ? update(items) : items);
  };

  const sessionUrl = (chat) => {
    const base = urls.sessionManageBase || "/dashboard/session/0";
    return base.replace(/0$/, encodeURIComponent(String(chat.id)));
  };

  const beginRename = (chat) => {
    setChatMenu(null);
    setChatNotice(null);
    setEditingChatId(chat.id);
    setEditingTitle(chat.title || "");
  };

  const renameChat = async (event, chat) => {
    event.preventDefault();
    if (pendingChatId !== null) return;
    const title = editingTitle.trim().replace(/\s+/g, " ");
    if (!title) {
      setChatNotice({ message: "A conversation title cannot be empty.", error: true });
      return;
    }
    if (title.length > 80) {
      setChatNotice({ message: "Titles must be 80 characters or fewer.", error: true });
      return;
    }

    setPendingChatId(chat.id);
    setChatNotice(null);
    try {
      const { payload } = await apiRequest(sessionUrl(chat), {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": props.csrfToken || "",
        },
        body: JSON.stringify({ title }),
      });
      if (!payload || typeof payload.title !== "string") {
        throw new ApiError("The server returned an invalid rename response.");
      }
      updateChatLists((items) => items.map((item) => item.id === chat.id ? { ...item, title: payload.title } : item));
      setEditingChatId(null);
      setChatNotice({ message: "Conversation renamed.", error: false });
    } catch (error) {
      setChatNotice({
        message: error instanceof ApiError ? error.message : "Could not rename this conversation.",
        error: true,
      });
    } finally {
      setPendingChatId(null);
    }
  };

  const deleteChat = async () => {
    const chat = confirmDelete;
    if (!chat || pendingChatId !== null) return;
    setPendingChatId(chat.id);
    setChatNotice(null);
    try {
      const { payload } = await apiRequest(sessionUrl(chat), {
        method: "DELETE",
        headers: { "X-CSRFToken": props.csrfToken || "" },
      });
      if (!payload || payload.deleted !== true) {
        throw new ApiError("The server did not confirm that the conversation was deleted.");
      }
      updateChatLists((items) => items.filter((item) => item.id !== chat.id));
      setConfirmDelete(null);
      setChatNotice({ message: "Conversation deleted.", error: false });
      if (chat.active || Number(props.activeSessionId) === Number(chat.id)) {
        window.location.assign(urls.home || "/");
      }
    } catch (error) {
      setChatNotice({
        message: error instanceof ApiError ? error.message : "Could not delete this conversation.",
        error: true,
      });
    } finally {
      setPendingChatId(null);
    }
  };

  const togglePinned = async (chat) => {
    if (pendingChatId !== null) return;
    setPendingChatId(chat.id);
    setChatMenu(null);
    setChatNotice(null);
    try {
      const { payload } = await apiRequest(sessionUrl(chat), {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": props.csrfToken || "",
        },
        body: JSON.stringify({ pinned: !chat.pinned }),
      });
      if (!payload || typeof payload.pinned !== "boolean") {
        throw new ApiError("The server returned an invalid pin response.");
      }
      updateChatLists((items) => items.map((item) => item.id === chat.id
        ? { ...item, pinned: payload.pinned }
        : item));
      setChatNotice({ message: payload.pinned ? "Conversation pinned." : "Conversation unpinned.", error: false });
    } catch (error) {
      setChatNotice({
        message: error instanceof ApiError ? error.message : "Could not update this conversation.",
        error: true,
      });
    } finally {
      setPendingChatId(null);
    }
  };

  const showChatMenu = (event, chat) => {
    event.preventDefault();
    event.stopPropagation();
    chatMenuTriggerRef.current = event.currentTarget;
    const rect = event.currentTarget.getBoundingClientRect();
    const menuWidth = 180;
    setChatMenu({
      id: chat.id,
      left: Math.max(8, Math.min(rect.right - menuWidth, window.innerWidth - menuWidth - 8)),
      top: Math.max(8, Math.min(rect.bottom + 4, window.innerHeight - 148)),
    });
  };

  const visibleChats = searchQuery.trim() ? (searchResults || []) : chats;
  const pinnedChats = visibleChats.filter((chat) => chat.pinned)
    .sort((a, b) => new Date(b.createdAt || 0) - new Date(a.createdAt || 0));
  const dateGroups = groupChatsByDate(visibleChats.filter((chat) => !chat.pinned));
  const findChat = (id) => (searchResults || []).find((item) => item.id === id)
    || chats.find((item) => item.id === id);
  const renderChatRow = (chat) => (
    <div className={"app-chat-row" + (chat.active ? " is-active" : "")} key={chat.id}>
      <a
        className="app-chat-link"
        href={chat.url || ("/dashboard/session/" + chat.id + "/conversation")}
        title={chat.title}
        onClick={() => setOpen(false)}
      >
        <span className="app-chat-title">{chat.title}</span>
        <small>{chat.date}</small>
      </a>
      <button
        className="app-chat-menu-trigger"
        type="button"
        aria-label={"Actions for " + chat.title}
        aria-haspopup="menu"
        aria-expanded={chatMenu?.id === chat.id}
        aria-controls={"app-chat-menu-" + chat.id}
        onClick={(event) => chatMenu?.id === chat.id ? setChatMenu(null) : showChatMenu(event, chat)}
      >
        <i className="bi bi-three-dots" aria-hidden="true" />
      </button>
      {editingChatId === chat.id && (
        <form className="app-chat-rename" onSubmit={(event) => renameChat(event, chat)}>
          <label className="visually-hidden" htmlFor={"rename-chat-" + chat.id}>Conversation title</label>
          <input
            id={"rename-chat-" + chat.id}
            type="text"
            value={editingTitle}
            maxLength={80}
            autoFocus
            onChange={(event) => {
              setEditingTitle(event.target.value);
              if (chatNotice?.error) setChatNotice(null);
            }}
          />
          <div className="app-chat-rename-actions">
            <button type="submit" disabled={pendingChatId !== null}>Save</button>
            <button type="button" onClick={() => setEditingChatId(null)} disabled={pendingChatId !== null}>Cancel</button>
          </div>
        </form>
      )}
    </div>
  );

  if (!props.authenticated) return null;

  return (
    <>
      <header className="app-header" role="banner">
        <div className="app-header-left">
          <button className="app-menu-button" type="button" aria-label={open ? labels.closeMenu || "Close menu" : labels.openMenu || "Open menu"} aria-expanded={open} aria-controls="primary-navigation" onClick={() => setOpen(!open)}>
            <i className={"bi " + (open ? "bi-x-lg" : "bi-list")} aria-hidden="true" />
          </button>
          <a className="app-brand app-header-brand" href={brandHref} aria-label="alalAI home">
            <img className="app-brand-logo" src="/static/images/alalai-logo.png" alt="" />
            <span className="app-brand-word">alal<span>AI</span></span>
          </a>
        </div>
        <div className="app-header-actions">
          <ThemeToggle />
        </div>
      </header>
      {open && <button className="app-drawer-backdrop" type="button" aria-label={labels.closeMenu || "Close menu"} onClick={() => setOpen(false)} />}
      <aside id="primary-navigation" className={"app-sidebar" + (isAdmin ? " app-sidebar-admin" : "") + (open ? " is-open" : "") + (collapsed ? " is-collapsed" : "")} aria-label={labels.primaryNavigation || "Primary navigation"}>
        <div className="app-sidebar-actions">
          {isAdmin ? (
            <div className="app-admin-badge"><i className="bi bi-shield-lock" aria-hidden="true" /><span>{labels.adminConsole || "Admin console"}</span></div>
          ) : (
            <a className="app-new-chat" href={urls.home || "/"} aria-label={labels.newChat || "New chat"} title={collapsed ? (labels.newChat || "New chat") : undefined} onClick={() => setOpen(false)}>
              <i className="bi bi-plus-lg" aria-hidden="true" /><span>{labels.newChat || "New chat"}</span>
            </a>
          )}
          <button
            className="app-collapse-button"
            type="button"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!collapsed}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => setCollapsed(!collapsed)}
          >
            <i className={"bi " + (collapsed ? "bi-arrow-bar-right" : "bi-arrow-bar-left")} aria-hidden="true" />
          </button>
        </div>
        <div className="app-sidebar-section">
          <p className="app-section-label">{isAdmin ? labels.adminSection || "Administration" : labels.workspace || "Workspace"}</p>
          <nav className="app-main-nav">
            {links.map((link) => (
              <a href={link.href} key={link.href} className={link.active ? "is-active" : undefined} aria-current={link.active ? "page" : undefined} aria-label={link.label} title={collapsed ? link.label : undefined} onClick={() => setOpen(false)}>
                <i className={"bi " + link.icon} aria-hidden="true" /><span>{link.label}</span>
              </a>
            ))}
          </nav>
          {isAdmin && (
            <a className="app-admin-switch" href={urls.home || "/"} aria-label={labels.viewUserSite || "View user site"} title={collapsed ? (labels.viewUserSite || "View user site") : undefined} onClick={() => setOpen(false)}>
              <i className="bi bi-box-arrow-up-right" aria-hidden="true" /><span>{labels.viewUserSite || "View user site"}</span>
            </a>
          )}
        </div>
        {props.authenticated && !isAdmin && (
          <section className="app-recent-chats" aria-label={labels.recentChats || "Recent chats"}>
            <div className="app-recent-heading">
              <p className="app-section-label">{labels.recentChats || "Recent chats"}</p>
              <button
                className="app-chat-search-toggle"
                type="button"
                aria-label={searchOpen ? "Close conversation search" : "Search conversations"}
                aria-expanded={searchOpen}
                title={searchOpen ? "Close search" : "Search conversations"}
                onClick={() => {
                  setSearchOpen(!searchOpen);
                  setSearchQuery("");
                  setSearchResults(null);
                  setSearchError("");
                }}
              >
                <i className={"bi " + (searchOpen ? "bi-x-lg" : "bi-search")} aria-hidden="true" />
              </button>
            </div>
            {searchOpen && (
              <label className="app-chat-search">
                <i className="bi bi-search" aria-hidden="true" />
                <input
                  type="search"
                  value={searchQuery}
                  maxLength={100}
                  placeholder="Search conversations"
                  aria-label="Search conversations by title"
                  onChange={(event) => setSearchQuery(event.target.value)}
                />
              </label>
            )}
            <div className="app-chat-list">
              {pinnedChats.length > 0 && (
                <section className="app-chat-group">
                  <p className="app-chat-group-label">Pinned</p>
                  {pinnedChats.map(renderChatRow)}
                </section>
              )}
              {dateGroups.map((group) => (
                <section className="app-chat-group" key={group.label}>
                  <p className="app-chat-group-label">{group.label}</p>
                  {group.chats.map(renderChatRow)}
                </section>
              ))}
              {searchLoading && <p className="app-empty-chats" role="status">Searching…</p>}
              {searchError && <p className="app-chat-search-error" role="alert">{searchError}</p>}
              {!searchLoading && !searchError && visibleChats.length === 0 && (
                <p className="app-empty-chats">
                  {searchQuery.trim() ? "No conversations match your search." : (labels.noChats || "Your saved troubleshooting chats will appear here.")}
                </p>
              )}
            </div>
            <a className="app-view-all-chats" href={urls.history || "/dashboard/history"} onClick={() => setOpen(false)}>
              View all chats
            </a>
            {chatNotice && (
              <p className={"app-chat-notice" + (chatNotice.error ? " is-error" : "")} role={chatNotice.error ? "alert" : "status"}>
                {chatNotice.message}
              </p>
            )}
          </section>
        )}
        <div className="app-account app-sidebar-account">
          <div className="app-account-menu-wrap">
            <button
              ref={accountMenuTriggerRef}
              type="button"
              className={"app-account-profile app-account-menu-toggle" + (accountMenuOpen ? " is-open" : "")}
              aria-haspopup="menu"
              aria-expanded={accountMenuOpen}
              aria-controls="app-account-menu"
              aria-label={props.name || labels.account || "Account settings"}
              title={collapsed ? (props.name || labels.account || "Account settings") : undefined}
              onClick={() => setAccountMenuOpen(!accountMenuOpen)}
            >
              <span className="app-avatar">{(props.name || "U").slice(0, 1).toUpperCase()}</span>
              <span className="app-account-name">{props.name || labels.account || "Account"}<small>{isAdmin ? (labels.adminAccount || "Administrator") : (labels.account || "Account settings")}</small></span>
              <i className="bi bi-chevron-expand app-account-chevron" aria-hidden="true" />
            </button>
            {accountMenuOpen && (
              <div
                className="app-account-menu"
                id="app-account-menu"
                role="menu"
                aria-label={labels.account || "Account"}
                ref={accountMenuRef}
                onKeyDown={handleAccountMenuKeyDown}
              >
                <a
                  role="menuitem"
                  href={urls.profile || "/account/profile"}
                  onClick={() => {
                    setAccountMenuOpen(false);
                    setOpen(false);
                  }}
                >
                  <i className="bi bi-person" aria-hidden="true" />
                  <span>My Profile</span>
                </a>
                <a
                  role="menuitem"
                  href={urls.settings || "/account/settings"}
                  onClick={() => {
                    setAccountMenuOpen(false);
                    setOpen(false);
                  }}
                >
                  <i className="bi bi-gear" aria-hidden="true" />
                  <span>Settings</span>
                </a>
                <a
                  role="menuitem"
                  href={urls.help || "/help"}
                  onClick={() => {
                    setAccountMenuOpen(false);
                    setOpen(false);
                  }}
                >
                  <i className="bi bi-question-circle" aria-hidden="true" />
                  <span>Help</span>
                </a>
              </div>
            )}
          </div>
          <form method="post" action={urls.logout || "/logout"}>
            <input type="hidden" name="csrf_token" value={props.csrfToken || ""} />
            <button type="submit" className="app-logout" aria-label={labels.logOut || "Log out"} title={collapsed ? (labels.logOut || "Log out") : undefined}><i className="bi bi-box-arrow-right" aria-hidden="true" /><span>{labels.logOut || "Log out"}</span></button>
          </form>
        </div>
      </aside>
      {chatMenu && createPortal(
        <div
          id={"app-chat-menu-" + chatMenu.id}
          className="app-chat-menu"
          role="menu"
          ref={chatMenuRef}
          style={{ left: chatMenu.left, top: chatMenu.top }}
        >
          <button type="button" role="menuitem" onClick={() => {
            const chat = findChat(chatMenu.id);
            if (chat) beginRename(chat);
          }}>
            <i className="bi bi-pencil" aria-hidden="true" />Rename
          </button>
          <button type="button" role="menuitem" onClick={() => {
            const chat = findChat(chatMenu.id);
            if (chat) togglePinned(chat);
          }}>
            <i className={"bi " + (findChat(chatMenu.id)?.pinned ? "bi-pin-angle-fill" : "bi-pin-angle")} aria-hidden="true" />
            {findChat(chatMenu.id)?.pinned ? "Unpin" : "Pin"}
          </button>
          <button type="button" role="menuitem" className="is-danger" onClick={() => {
            const chat = findChat(chatMenu.id);
            setChatMenu(null);
            setChatNotice(null);
            if (chat) setConfirmDelete(chat);
          }}>
            <i className="bi bi-trash3" aria-hidden="true" />Delete
          </button>
        </div>,
        document.body,
      )}
      {confirmDelete && createPortal(
        <div
          className="app-chat-dialog-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && pendingChatId === null) setConfirmDelete(null);
          }}
        >
          <section
            className="app-chat-delete-dialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="app-chat-delete-title"
            aria-describedby="app-chat-delete-description"
            tabIndex={-1}
            ref={deleteDialogRef}
            onKeyDown={(event) => {
              if (event.key !== "Tab") return;
              const buttons = Array.from(event.currentTarget.querySelectorAll("button:not(:disabled)"));
              if (!buttons.length) return;
              const first = buttons[0];
              const last = buttons[buttons.length - 1];
              if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last.focus();
              } else if (!event.shiftKey && document.activeElement === last) {
                event.preventDefault();
                first.focus();
              }
            }}
          >
            <h2 id="app-chat-delete-title">Delete conversation?</h2>
            <p id="app-chat-delete-description">
              "{confirmDelete.title}" will be permanently deleted, including its saved answers and report data.
            </p>
            {chatNotice?.error && <p className="app-chat-notice is-error" role="alert">{chatNotice.message}</p>}
            <div className="app-chat-dialog-actions">
              <button type="button" onClick={() => setConfirmDelete(null)} disabled={pendingChatId !== null}>Cancel</button>
              <button type="button" className="is-danger" onClick={deleteChat} disabled={pendingChatId !== null}>
                {pendingChatId === confirmDelete.id ? "Deleting…" : "Delete"}
              </button>
            </div>
          </section>
        </div>,
        document.body,
      )}
    </>
  );
}


const ALLOWED_IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp"];
const MAX_ATTACHMENT_BYTES = 4 * 1024 * 1024;
const MAX_TOTAL_BYTES = 4_500_000;
const MAX_ATTACHMENTS = 3;
const CUSTOM_BRAND = "__custom_brand__";
const CUSTOM_MODEL = "__custom_model__";

const DEFAULT_DEVICE_TYPES = [
  { key: "laptop", label: "Laptop", icon: "bi-laptop" },
  { key: "desktop", label: "Desktop PC", icon: "bi-pc-display" },
  { key: "router", label: "Router / Wi-Fi", icon: "bi-router" },
];
const LEGACY_SAVED_DEVICE_TYPES = [
  { key: "all-in-one", label: "All-in-one", icon: "bi-display" },
  { key: "other", label: "Other computer", icon: "bi-cpu" },
];

function sniffImageBytes(bytes) {
  if (!bytes || bytes.length < 12) return "";
  if (bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47) return "image/png";
  if (bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return "image/jpeg";
  if (
    bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46
    && bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50
  ) return "image/webp";
  return "";
}

async function validateImageFile(file) {
  if (!file) return { ok: false, error: "Choose an image to attach." };
  if (!file.size) return { ok: false, error: "That image is empty. Choose another image and try again." };
  if (file.size > MAX_ATTACHMENT_BYTES) return { ok: false, error: "Each image must be 4 MB or smaller." };
  let mime = "";
  try {
    const buffer = await file.slice(0, 16).arrayBuffer();
    mime = sniffImageBytes(new Uint8Array(buffer));
  } catch {
    mime = ALLOWED_IMAGE_TYPES.includes(file.type) ? file.type : "";
  }
  if (!mime || !ALLOWED_IMAGE_TYPES.includes(mime)) {
    return { ok: false, error: "Attach PNG, JPG or WebP images only." };
  }
  return { ok: true, mime };
}

function formatFileSize(bytes) {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function ChatWelcome() {
  const [message, setMessage] = useState("");
  const [notice, setNotice] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [speechAvailable, setSpeechAvailable] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState("");
  const [voiceStatusError, setVoiceStatusError] = useState(false);

  const [selectedDeviceId, setSelectedDeviceId] = useState("");
  const [deviceType, setDeviceType] = useState("");
  const [brandChoice, setBrandChoice] = useState("");
  const [customBrand, setCustomBrand] = useState("");
  const [modelChoice, setModelChoice] = useState("");
  const [customModel, setCustomModel] = useState("");

  const [attachments, setAttachments] = useState([]);
  const [attachmentError, setAttachmentError] = useState("");
  const [attachmentMenuOpen, setAttachmentMenuOpen] = useState(false);
  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraStatus, setCameraStatus] = useState("idle");
  const [cameraError, setCameraError] = useState("");
  const [cameraSupported] = useState(() => {
    if (typeof navigator !== "undefined" && navigator.mediaDevices
      && typeof navigator.mediaDevices.getUserMedia === "function") return true;
    if (typeof document === "undefined") return false;
    return "capture" in document.createElement("input");
  });

  const textareaRef = useRef(null);
  const recognitionConstructorRef = useRef(null);
  const recognitionRef = useRef(null);
  const attachmentsRef = useRef([]);
  const previewUrlsRef = useRef(new Set());
  const attachmentSeqRef = useRef(0);
  const imageInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const attachTriggerRef = useRef(null);
  const attachMenuRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const cameraDialogRef = useRef(null);

  const chatPropsNode = document.getElementById("chat-welcome-props");
  const chatProps = chatPropsNode ? JSON.parse(chatPropsNode.textContent || "{}") : {};
  const savedDevices = Array.isArray(chatProps.devices) ? chatProps.devices : [];
  const deviceTypes = Array.isArray(chatProps.deviceTypes) && chatProps.deviceTypes.length
    ? chatProps.deviceTypes
    : DEFAULT_DEVICE_TYPES;
  const selectedSavedDevice = savedDevices.find((item) => String(item.id) === String(selectedDeviceId)) || null;
  const deviceTypeOptions = [
    ...deviceTypes,
    ...LEGACY_SAVED_DEVICE_TYPES.filter((item) => item.key === selectedSavedDevice?.typeKey),
  ];
  const brandGroups = chatProps.brandOptions || {};
  const modelCatalog = chatProps.modelOptions || {};
  const maxAttachments = Math.min(Number(chatProps.attachmentConfig?.maxFiles) || MAX_ATTACHMENTS, MAX_ATTACHMENTS);
  const deviceManageUrl = chatProps.deviceUrls?.manage || "/dashboard/devices";
  const deviceAddUrl = chatProps.deviceUrls?.add || "/dashboard/devices/add";

  const brandListFor = (type) => {
    const group = type === "router" ? brandGroups.networking : brandGroups.computer;
    const list = Array.isArray(group) && group.length ? group : [{ value: "general", label: "Other / not sure" }];
    return list;
  };
  const activeBrands = brandListFor(deviceType);
  const catalogModels = brandChoice && brandChoice !== CUSTOM_BRAND && brandChoice !== "general"
    ? (Array.isArray(modelCatalog[brandChoice]) ? modelCatalog[brandChoice] : [])
    : [];
  const currentTypeOption = deviceTypeOptions.find((item) => item.key === deviceType) || null;
  const currentBrandOption = activeBrands.find((item) => item.value === brandChoice) || null;
  const typeLabel = currentTypeOption?.label || "";
  const brandLabel = brandChoice === CUSTOM_BRAND
    ? customBrand.trim()
    : brandChoice && brandChoice !== "general"
      ? (currentBrandOption?.label || "")
      : "";
  const modelValue = modelChoice === CUSTOM_MODEL
    ? customModel.trim()
    : modelChoice && modelChoice !== CUSTOM_MODEL
      ? modelChoice
      : catalogModels.length === 0
        ? customModel.trim()
        : "";
  const hasDeviceSelection = Boolean(typeLabel || brandLabel || modelValue);
  const attachmentsChecking = attachments.some((item) => item.status !== "ready");
  const attachmentsFull = attachments.length >= maxAttachments;

  const commitAttachments = (updater) => {
    const next = typeof updater === "function" ? updater(attachmentsRef.current) : updater;
    attachmentsRef.current = next;
    setAttachments(next);
  };

  const removeAttachment = (id) => {
    const item = attachmentsRef.current.find((entry) => entry.id === id);
    if (item?.previewUrl) {
      URL.revokeObjectURL(item.previewUrl);
      previewUrlsRef.current.delete(item.previewUrl);
    }
    commitAttachments((items) => items.filter((entry) => entry.id !== id));
    setAttachmentError("");
  };

  const addAttachmentFiles = async (fileList) => {
    const incoming = Array.from(fileList || []);
    if (!incoming.length) return;
    setAttachmentError("");
    for (const file of incoming) {
      if (attachmentsRef.current.length >= maxAttachments) {
        setAttachmentError(`You can attach up to ${maxAttachments} images per message.`);
        break;
      }
      if (!file || !file.size) {
        setAttachmentError("That image is empty. Choose another image and try again.");
        continue;
      }
      if (file.size > MAX_ATTACHMENT_BYTES) {
        setAttachmentError("Each image must be 4 MB or smaller.");
        continue;
      }
      const currentTotal = attachmentsRef.current.reduce((sum, item) => sum + (item.file?.size || 0), 0);
      if (currentTotal + file.size > MAX_TOTAL_BYTES) {
        setAttachmentError("Attached images are too large together. Choose smaller images.");
        continue;
      }
      const id = ++attachmentSeqRef.current;
      const previewUrl = URL.createObjectURL(file);
      previewUrlsRef.current.add(previewUrl);
      const entry = {
        id,
        file,
        name: file.name || "image",
        size: file.size,
        previewUrl,
        status: "checking",
      };
      commitAttachments((items) => [...items, entry]);
      const result = await validateImageFile(file);
      if (!result.ok) {
        URL.revokeObjectURL(previewUrl);
        previewUrlsRef.current.delete(previewUrl);
        commitAttachments((items) => items.filter((item) => item.id !== id));
        setAttachmentError(result.error);
        continue;
      }
      commitAttachments((items) => items.map((item) => (
        item.id === id ? { ...item, status: "ready", mime: result.mime } : item
      )));
    }
  };

  const handleFileInput = (event) => {
    const files = Array.from(event.target.files || []);
    event.target.value = "";
    if (files.length) addAttachmentFiles(files);
  };

  const stopCameraStream = () => {
    const stream = streamRef.current;
    streamRef.current = null;
    if (stream) stream.getTracks().forEach((track) => track.stop());
    if (videoRef.current) videoRef.current.srcObject = null;
  };

  const closeCamera = () => {
    stopCameraStream();
    setCameraOpen(false);
    setCameraStatus("idle");
    setCameraError("");
  };

  const requestCamera = async () => {
    if (typeof navigator === "undefined" || !navigator.mediaDevices
      || typeof navigator.mediaDevices.getUserMedia !== "function") {
      setCameraStatus("error");
      setCameraError("Camera access is not supported on this browser. Upload an image instead.");
      return;
    }
    setCameraStatus("requesting");
    setCameraError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      streamRef.current = stream;
      setCameraStatus("ready");
    } catch (error) {
      stopCameraStream();
      const name = error?.name || "";
      let message = "Could not open the camera. Check your camera and try again, or upload an image instead.";
      if (name === "NotAllowedError" || name === "PermissionDeniedError" || name === "SecurityError") {
        message = "Camera permission was denied. Allow camera access in your browser, or upload an image instead.";
      } else if (name === "NotFoundError" || name === "DevicesNotFoundError") {
        message = "No camera was found on this device. Upload an image instead.";
      } else if (name === "NotReadableError" || name === "TrackStartError") {
        message = "The camera is already in use by another app. Close it and try again, or upload an image instead.";
      }
      setCameraStatus("error");
      setCameraError(message);
    }
  };

  const openCamera = () => {
    setAttachmentMenuOpen(false);
    if (!cameraSupported) {
      setAttachmentError("Camera is not supported on this browser. Upload an image instead.");
      return;
    }
    if (attachmentsFull) {
      setAttachmentError(`You can attach up to ${maxAttachments} images per message.`);
      return;
    }
    if (typeof navigator === "undefined" || !navigator.mediaDevices
      || typeof navigator.mediaDevices.getUserMedia !== "function") {
      cameraInputRef.current?.click();
      return;
    }
    setCameraError("");
    setCameraOpen(true);
    requestCamera();
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video || cameraStatus !== "ready") return;
    const width = video.videoWidth || 1280;
    const height = video.videoHeight || 720;
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    if (!context) {
      setCameraError("Could not capture a photo. Upload an image instead.");
      return;
    }
    context.drawImage(video, 0, 0, width, height);
    canvas.toBlob((blob) => {
      if (!blob) {
        setCameraError("Could not capture a photo. Please try again.");
        return;
      }
      const stamp = new Date().toISOString().replace(/[-:.TZ]/g, "").slice(0, 14);
      const file = new File([blob], `camera-photo-${stamp}.jpg`, { type: "image/jpeg" });
      closeCamera();
      addAttachmentFiles([file]);
    }, "image/jpeg", 0.9);
  };

  const clearSelectedDevice = () => {
    setSelectedDeviceId("");
    setDeviceType("");
    setBrandChoice("");
    setCustomBrand("");
    setModelChoice("");
    setCustomModel("");
  };

  const handleSavedDeviceChange = (event) => {
    const value = event.target.value;
    if (!value) {
      clearSelectedDevice();
      return;
    }
    const saved = savedDevices.find((item) => String(item.id) === String(value));
    if (!saved) return;
    setSelectedDeviceId(String(saved.id));
    const nextType = deviceTypes.some((item) => item.key === saved.typeKey)
      || LEGACY_SAVED_DEVICE_TYPES.some((item) => item.key === saved.typeKey)
      ? saved.typeKey
      : "";
    setDeviceType(nextType);
    const list = brandListFor(nextType);
    const rawBrand = String(saved.brand || "").trim();
    let nextBrand = "";
    let nextCustomBrand = "";
    if (rawBrand) {
      const match = list.find((item) => (
        String(item.value).toLowerCase() === rawBrand.toLowerCase()
        || String(item.label).toLowerCase() === rawBrand.toLowerCase()
      ));
      if (match && match.value !== "general") {
        nextBrand = match.value;
      } else {
        nextBrand = CUSTOM_BRAND;
        nextCustomBrand = rawBrand;
      }
    }
    setBrandChoice(nextBrand);
    setCustomBrand(nextCustomBrand);
    const rawModel = String(saved.model || "").trim();
    const models = nextBrand && nextBrand !== CUSTOM_BRAND && nextBrand !== "general"
      ? (Array.isArray(modelCatalog[nextBrand]) ? modelCatalog[nextBrand] : [])
      : [];
    if (!rawModel) {
      setModelChoice("");
      setCustomModel("");
    } else {
      const modelMatch = models.find((item) => (
        String(item.value).toLowerCase() === rawModel.toLowerCase()
        || String(item.label).toLowerCase() === rawModel.toLowerCase()
      ));
      if (modelMatch) {
        setModelChoice(String(modelMatch.value));
        setCustomModel("");
      } else if (models.length) {
        setModelChoice(CUSTOM_MODEL);
        setCustomModel(rawModel);
      } else {
        setModelChoice("");
        setCustomModel(rawModel);
      }
    }
  };

  const handleDeviceTypeChange = (event) => {
    const nextType = event.target.value;
    setSelectedDeviceId("");
    setDeviceType(nextType);
    const list = brandListFor(nextType);
    const brandStillValid = brandChoice === "" || brandChoice === CUSTOM_BRAND
      || list.some((item) => item.value === brandChoice);
    if (!brandStillValid) {
      setBrandChoice("");
      setCustomBrand("");
    }
    setModelChoice("");
    setCustomModel("");
  };

  const handleBrandChange = (event) => {
    const next = event.target.value;
    setSelectedDeviceId("");
    setBrandChoice(next);
    setModelChoice("");
    setCustomModel("");
    if (next !== CUSTOM_BRAND) setCustomBrand("");
  };

  const handleModelChange = (event) => {
    const next = event.target.value;
    setSelectedDeviceId("");
    setModelChoice(next);
    if (next !== CUSTOM_MODEL) setCustomModel("");
  };

  useEffect(() => {
    textareaRef.current?.focus();
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (typeof Recognition === "function") {
      recognitionConstructorRef.current = Recognition;
      setSpeechAvailable(true);
    } else {
      setVoiceStatus(chatProps.speechUnsupportedMessage || "Voice input is not supported by this browser.");
    }

    return () => {
      recognitionRef.current?.abort();
      recognitionRef.current = null;
    };
  }, []);

  useEffect(() => () => {
    previewUrlsRef.current.forEach((url) => URL.revokeObjectURL(url));
    previewUrlsRef.current.clear();
    const stream = streamRef.current;
    streamRef.current = null;
    if (stream) stream.getTracks().forEach((track) => track.stop());
  }, []);

  useEffect(() => {
    if (!cameraOpen || cameraStatus !== "ready") return;
    const video = videoRef.current;
    const stream = streamRef.current;
    if (!video || !stream) return;
    video.srcObject = stream;
    const playResult = video.play();
    if (playResult && typeof playResult.catch === "function") playResult.catch(() => {});
  }, [cameraOpen, cameraStatus]);

  useEffect(() => {
    if (!cameraOpen) return undefined;
    const onKey = (event) => {
      if (event.key === "Escape") closeCamera();
    };
    window.addEventListener("keydown", onKey);
    cameraDialogRef.current?.focus();
    return () => window.removeEventListener("keydown", onKey);
  }, [cameraOpen]);

  useEffect(() => {
    if (!attachmentMenuOpen) return undefined;
    const closeOnOutside = (event) => {
      if (!(event.target instanceof Element)) return;
      if (event.target.closest(".chat-attach-wrap")) return;
      setAttachmentMenuOpen(false);
    };
    const closeOnEscape = (event) => {
      if (event.key !== "Escape") return;
      setAttachmentMenuOpen(false);
      attachTriggerRef.current?.focus();
    };
    document.addEventListener("pointerdown", closeOnOutside);
    window.addEventListener("keydown", closeOnEscape);
    attachMenuRef.current?.querySelector('[role="menuitem"]:not(:disabled)')?.focus();
    return () => {
      document.removeEventListener("pointerdown", closeOnOutside);
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [attachmentMenuOpen]);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    const resize = () => {
      const maxHeight = 160;
      const minHeight = 38;
      // Measure from one row so the field starts compact and grows only with the message.
      const rows = textarea.rows;
      textarea.rows = 1;
      textarea.style.height = "auto";
      const nextHeight = Math.min(Math.max(textarea.scrollHeight, minHeight), maxHeight);
      textarea.style.height = `${nextHeight}px`;
      textarea.style.overflowY = textarea.scrollHeight > maxHeight ? "auto" : "hidden";
      textarea.rows = rows;
    };
    resize();
    window.addEventListener("resize", resize);
    return () => window.removeEventListener("resize", resize);
  }, [message]);

  const toggleVoiceInput = () => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        try {
          recognitionRef.current.abort();
        } catch {
          // Recognition may already have stopped.
        }
        recognitionRef.current = null;
        setListening(false);
        setVoiceStatusError(true);
        setVoiceStatus(chatProps.speechErrorMessage || "Speech input failed. Please type the problem instead.");
      }
      return;
    }
    const Recognition = recognitionConstructorRef.current;
    if (!Recognition || submitting) return;

    let recognition;
    let receivedSpeech = false;
    let recognitionError = false;
    try {
      recognition = new Recognition();
      recognition.lang = chatProps.speechLanguage || "en-US";
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;
      recognitionRef.current = recognition;
      setListening(true);
      setNotice("");
      setVoiceStatusError(false);
      setVoiceStatus(chatProps.listeningMessage || "Listening...");

      recognition.onresult = (event) => {
        const result = event.results?.[event.resultIndex] || event.results?.[0];
        const transcript = result?.[0]?.transcript?.trim();
        if (!transcript) return;
        setMessage((current) => [current.trim(), transcript].filter(Boolean).join(" "));
        setVoiceStatus(chatProps.readyMessage || "Speech added. Review it, then start troubleshooting.");
        receivedSpeech = true;
      };
      recognition.onerror = (event) => {
        recognitionError = true;
        if (recognitionRef.current === recognition) recognitionRef.current = null;
        setListening(false);
        const denied = event.error === "not-allowed" || event.error === "service-not-allowed";
        setVoiceStatusError(true);
        setVoiceStatus(denied
          ? (chatProps.permissionDeniedMessage || "Microphone access was denied. You can type instead.")
          : event.error === "no-speech"
            ? (chatProps.noSpeechMessage || "No speech was detected. Try again or type the problem.")
            : (chatProps.speechErrorMessage || "Speech input failed. Please type the problem instead."));
      };
      recognition.onend = () => {
        if (recognitionRef.current !== recognition) return;
        recognitionRef.current = null;
        setListening(false);
        if (!receivedSpeech && !recognitionError) {
          setVoiceStatusError(true);
          setVoiceStatus(chatProps.noSpeechMessage || "No speech was detected. Try again or type the problem.");
        }
      };
      recognition.start();
    } catch (error) {
      if (recognitionRef.current === recognition) recognitionRef.current = null;
      setListening(false);
      setVoiceStatusError(true);
      setVoiceStatus(error?.name === "NotAllowedError"
        ? (chatProps.permissionDeniedMessage || "Microphone access was denied. You can type instead.")
        : (chatProps.speechErrorMessage || "Speech input failed. Please type the problem instead."));
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const text = message.trim();
    if (submitting) return;
    if (attachmentsRef.current.some((item) => item.status !== "ready")) {
      setAttachmentError("Wait a moment for the attached images to finish checking.");
      return;
    }
    if (!text) {
      setVoiceStatus("");
      setNotice(attachmentsRef.current.length
        ? "Add a short description so alalAI can help with the attached image."
        : "");
      textareaRef.current?.focus();
      return;
    }
    setSubmitting(true);
    setNotice(attachmentsRef.current.length ? "Uploading images and starting troubleshooting..." : "Starting troubleshooting...");
    setVoiceStatus("");
    recognitionRef.current?.abort();
    recognitionRef.current = null;
    setListening(false);
    try {
      const files = attachmentsRef.current.map((item) => item.file);
      const { response, payload } = await postForm(chatProps.troubleshootUrl || "/troubleshoot", form, files);
      if (payload && typeof payload === "object" && typeof payload.greeting === "string") {
        setMessage("");
        setNotice(payload.greeting);
        setSubmitting(false);
        textareaRef.current?.focus();
        return;
      }
      if (payload && typeof payload === "object" && typeof payload.notice === "string") {
        setNotice(payload.notice);
        setSubmitting(false);
        textareaRef.current?.focus();
        return;
      }
      window.location.assign(response.url);
    } catch (error) {
      setNotice(error instanceof ApiError ? error.message : "Unable to start troubleshooting.");
      setSubmitting(false);
    }
  };

  const micLabel = listening
    ? (chatProps.stopRecordingLabel || "Stop voice input")
    : (chatProps.micLabel || "Use microphone to describe the problem");

  const saveMessage = (value) => {
    setMessage(value);
    if (notice) setNotice("");
  };

  return (
    <section className="chat-welcome" aria-labelledby="chat-welcome-title">
      <div className="chat-welcome-inner">
        <div className="chat-welcome-hero">
          <img
            className="chat-welcome-logo"
            src="/static/images/alalai-logo.png"
            alt=""
            aria-hidden="true"
          />
          <div className="chat-welcome-copy">
            <h1 id="chat-welcome-title">Welcome to alalAI.</h1>
            <p>How can I help you troubleshoot your device today?</p>
          </div>
        </div>
        <div className="chat-welcome-workspace">
          <div className="chat-device-panel" aria-label="Device selection">
            <div className="chat-device-bar-head">
              <span className="chat-device-bar-title">
                <i className="bi bi-pc-display-horizontal" aria-hidden="true" />
                Device details
                <em className="chat-device-optional">Optional</em>
              </span>
              <span className="chat-device-links">
                <a href={deviceAddUrl}><i className="bi bi-plus-lg" aria-hidden="true" /> Add device</a>
                <a href={deviceManageUrl}>My devices</a>
              </span>
            </div>
            <div className="chat-device-grid">
              {savedDevices.length > 0 && (
                <label className="chat-device-control chat-device-control-saved">
                  <span className="chat-device-control-label">
                    <i className="bi bi-bookmark-star" aria-hidden="true" /> Saved device
                  </span>
                  <span className="chat-device-select-wrap">
                    <select
                      value={selectedDeviceId}
                      aria-label="Saved device"
                      onChange={handleSavedDeviceChange}
                    >
                      <option value="">Choose a saved device</option>
                      {savedDevices.map((device) => {
                        const bits = [device.name];
                        if (device.isDefault) bits.push("Default");
                        else if (Number(device.useCount) > 1) bits.push("Frequent");
                        return (
                          <option key={device.id} value={String(device.id)}>
                            {bits.join(" · ")}
                          </option>
                        );
                      })}
                    </select>
                    <i className="bi bi-chevron-down" aria-hidden="true" />
                  </span>
                </label>
              )}
              <label className="chat-device-control">
                <span className="chat-device-control-label">
                  <i className="bi bi-laptop" aria-hidden="true" /> Device type
                </span>
                <span className="chat-device-select-wrap">
                  <select value={deviceType} aria-label="Device type" onChange={handleDeviceTypeChange}>
                    <option value="">Any / not sure</option>
                    {deviceTypeOptions.map((type) => (
                      <option
                        key={type.key}
                        value={type.key}
                        disabled={LEGACY_SAVED_DEVICE_TYPES.some((item) => item.key === type.key)}
                      >
                        {type.label}
                      </option>
                    ))}
                  </select>
                  <i className="bi bi-chevron-down" aria-hidden="true" />
                </span>
              </label>
              <label className="chat-device-control">
                <span className="chat-device-control-label">
                  <i className="bi bi-tag" aria-hidden="true" /> Brand
                </span>
                <span className="chat-device-select-wrap">
                  <select value={brandChoice} aria-label="Brand" onChange={handleBrandChange}>
                    <option value="">Any / not sure</option>
                    {activeBrands.map((brand) => (
                      <option key={brand.value} value={brand.value}>{brand.label}</option>
                    ))}
                    <option value={CUSTOM_BRAND}>Other brand (type manually)</option>
                  </select>
                  <i className="bi bi-chevron-down" aria-hidden="true" />
                </span>
              </label>
              {brandChoice === CUSTOM_BRAND && (
                <label className="chat-device-control">
                  <span className="chat-device-control-label">
                    <i className="bi bi-pencil" aria-hidden="true" /> Brand name
                  </span>
                  <input
                    type="text"
                    value={customBrand}
                    maxLength={60}
                    placeholder="e.g. Framework"
                    aria-label="Brand name"
                    autoComplete="off"
                    onChange={(event) => {
                      setSelectedDeviceId("");
                      setCustomBrand(event.target.value);
                    }}
                  />
                </label>
              )}
              {catalogModels.length > 0 ? (
                <>
                  <label className="chat-device-control">
                    <span className="chat-device-control-label">
                      <i className="bi bi-cpu" aria-hidden="true" /> Model
                    </span>
                    <span className="chat-device-select-wrap">
                      <select value={modelChoice} aria-label="Model" onChange={handleModelChange}>
                        <option value="">Any / not sure</option>
                        {catalogModels.map((model) => (
                          <option key={model.value} value={model.value}>{model.label}</option>
                        ))}
                        <option value={CUSTOM_MODEL}>Other model (type manually)</option>
                      </select>
                      <i className="bi bi-chevron-down" aria-hidden="true" />
                    </span>
                  </label>
                  {modelChoice === CUSTOM_MODEL && (
                    <label className="chat-device-control">
                      <span className="chat-device-control-label">
                        <i className="bi bi-pencil" aria-hidden="true" /> Model name
                      </span>
                      <input
                        type="text"
                        value={customModel}
                        maxLength={80}
                        placeholder="e.g. Aspire 5"
                        aria-label="Model name"
                        autoComplete="off"
                        onChange={(event) => {
                          setSelectedDeviceId("");
                          setCustomModel(event.target.value);
                        }}
                      />
                    </label>
                  )}
                </>
              ) : (
                <label className="chat-device-control">
                  <span className="chat-device-control-label">
                    <i className="bi bi-cpu" aria-hidden="true" /> Model
                  </span>
                  <input
                    type="text"
                    value={customModel}
                    maxLength={80}
                    placeholder="e.g. Aspire 5, Latitude 5400"
                    aria-label="Model"
                    autoComplete="off"
                    onChange={(event) => {
                      setSelectedDeviceId("");
                      setCustomModel(event.target.value);
                    }}
                  />
                </label>
              )}
            </div>
            {hasDeviceSelection && (
              <div className="chat-device-selected" role="status" aria-live="polite">
                <span className="chat-device-selected-label">
                  <i className="bi bi-check-circle-fill" aria-hidden="true" />
                  Device for this chat{selectedSavedDevice ? ` · ${selectedSavedDevice.name}` : ""}
                </span>
                <span className="chat-device-chips">
                  {typeLabel && (
                    <span className="chat-device-chip">
                      <i className="bi bi-laptop" aria-hidden="true" />{typeLabel}
                    </span>
                  )}
                  {brandLabel && (
                    <span className="chat-device-chip">
                      <i className="bi bi-tag" aria-hidden="true" />{brandLabel}
                    </span>
                  )}
                  {modelValue && (
                    <span className="chat-device-chip">
                      <i className="bi bi-cpu" aria-hidden="true" />{modelValue}
                    </span>
                  )}
                </span>
                <button
                  type="button"
                  className="chat-device-remove"
                  aria-label="Remove selected device"
                  title="Remove selected device"
                  onClick={clearSelectedDevice}
                >
                  <i className="bi bi-x-lg" aria-hidden="true" />
                </button>
              </div>
            )}
          </div>

          <form className="chat-welcome-form" action={chatProps.troubleshootUrl || "/troubleshoot"} method="post" onSubmit={submit}>
            <input type="hidden" name="csrf_token" value={props.csrfToken || ""} />
            <input type="hidden" name="intake_version" value="conversation-v1" />
            <input type="hidden" name="device_kind" value={currentTypeOption ? currentTypeOption.key : ""} />
            <input type="hidden" name="device_brand" value={brandLabel} />
            <input type="hidden" name="device_model" value={modelValue} />
            {selectedDeviceId && <input type="hidden" name="device_id" value={selectedDeviceId} />}

            {attachments.length > 0 && (
              <div className="chat-attachment-tray" aria-label="Attached images">
                {attachments.map((item) => (
                  <div className={"chat-attachment-item" + (item.status === "checking" ? " is-checking" : "")} key={item.id}>
                    <img className="chat-attachment-preview" src={item.previewUrl} alt={item.name} />
                    <span className="chat-attachment-meta">
                      <strong title={item.name}>{item.name}</strong>
                      <small>{item.status === "ready" ? formatFileSize(item.size) : "Checking image..."}</small>
                    </span>
                    {item.status === "checking" && (
                      <span className="chat-attachment-spinner" aria-hidden="true">
                        <i className="bi bi-arrow-repeat" />
                      </span>
                    )}
                    <button
                      type="button"
                      className="chat-attachment-remove"
                      aria-label={"Remove " + item.name}
                      title="Remove image"
                      onClick={() => removeAttachment(item.id)}
                    >
                      <i className="bi bi-x-lg" aria-hidden="true" />
                    </button>
                  </div>
                ))}
                <p className="chat-attachment-count" id="chat-attachment-count">{attachments.length} of {maxAttachments} images attached</p>
              </div>
            )}

            <div className="chat-welcome-composer">
              <label className="visually-hidden" htmlFor="chat-welcome-message">Describe the device problem</label>
              <textarea
                ref={textareaRef}
                id="chat-welcome-message"
                name="problem"
                rows="2"
                maxLength="1000"
                value={message}
                onChange={(event) => saveMessage(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
                placeholder="Describe the problem with your device..."
                aria-describedby={[notice && "chat-welcome-notice", attachmentError && "chat-attachment-error", voiceStatus && "chat-welcome-voice-status", attachments.length > 0 && "chat-attachment-count"].filter(Boolean).join(" ") || undefined}
              />
              <div className="chat-welcome-actions">
                <div className="chat-attach-wrap">
                  <button
                    ref={attachTriggerRef}
                    type="button"
                    className={"chat-welcome-attach" + (attachmentMenuOpen ? " is-open" : "")}
                    aria-label="Add an image"
                    title="Add an image"
                    aria-haspopup="menu"
                    aria-expanded={attachmentMenuOpen}
                    aria-controls="chat-attach-menu"
                    disabled={submitting}
                    onClick={() => setAttachmentMenuOpen((open) => !open)}
                  >
                    <i className="bi bi-plus-lg" aria-hidden="true" />
                  </button>
                  {attachmentMenuOpen && (
                    <div className="chat-attach-menu" id="chat-attach-menu" role="menu" aria-label="Add an image" ref={attachMenuRef}>
                      <button
                        type="button"
                        role="menuitem"
                        className="chat-attach-menu-item"
                        onClick={() => {
                          setAttachmentMenuOpen(false);
                          if (attachmentsFull) {
                            setAttachmentError(`You can attach up to ${maxAttachments} images per message.`);
                            return;
                          }
                          imageInputRef.current?.click();
                        }}
                      >
                        <span className="chat-attach-menu-icon"><i className="bi bi-image" aria-hidden="true" /></span>
                        <span>
                          <strong>Upload Image</strong>
                          <small>PNG, JPG or WebP · up to 4 MB</small>
                        </span>
                      </button>
                      {cameraSupported ? (
                        <button
                          type="button"
                          role="menuitem"
                          className="chat-attach-menu-item"
                          onClick={openCamera}
                        >
                          <span className="chat-attach-menu-icon"><i className="bi bi-camera" aria-hidden="true" /></span>
                          <span>
                            <strong>Take Photo / Open Camera</strong>
                            <small>Use your camera to capture the screen or error</small>
                          </span>
                        </button>
                      ) : (
                        <p className="chat-attach-menu-note">Camera is not supported on this browser.</p>
                      )}
                      <p className="chat-attach-menu-count">{attachments.length} of {maxAttachments} images attached</p>
                    </div>
                  )}
                </div>
                <button
                  type="button"
                  className={"chat-welcome-mic" + (listening ? " is-listening" : "")}
                  aria-label={micLabel}
                  aria-pressed={listening}
                  title={micLabel}
                  onClick={toggleVoiceInput}
                  disabled={!speechAvailable || submitting}
                >
                  <i className="bi bi-mic" aria-hidden="true" />
                </button>
                <button type="submit" className="chat-welcome-send" aria-label="Send message" title="Send" disabled={submitting || attachmentsChecking || !message.trim()}>
                  <i className={"bi " + (submitting ? "bi-arrow-repeat" : "bi-arrow-up")} aria-hidden="true" />
                </button>
              </div>
            </div>

            <input
              ref={imageInputRef}
              className="visually-hidden"
              type="file"
              accept="image/png,image/jpeg,image/webp"
              multiple
              tabIndex={-1}
              aria-hidden="true"
              onChange={handleFileInput}
            />
            <input
              ref={cameraInputRef}
              className="visually-hidden"
              type="file"
              accept="image/png,image/jpeg,image/webp"
              capture="environment"
              tabIndex={-1}
              aria-hidden="true"
              onChange={handleFileInput}
            />
          </form>

          {attachmentError && (
            <p className="chat-attachment-error" id="chat-attachment-error" role="alert">{attachmentError}</p>
          )}
          {notice && <p className="chat-welcome-notice" id="chat-welcome-notice" role="status">{notice}</p>}
          {voiceStatus && (
            <p
              className={"chat-welcome-voice-status" + (voiceStatusError ? " is-error" : "")}
              id="chat-welcome-voice-status"
              role="status"
              aria-live="polite"
            >
              {voiceStatus}
            </p>
          )}
        </div>
      </div>

      {cameraOpen && createPortal(
        <div
          className="chat-camera-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeCamera();
          }}
        >
          <section
            className="chat-camera-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="chat-camera-title"
            tabIndex={-1}
            ref={cameraDialogRef}
          >
            <header className="chat-camera-head">
              <div>
                <h2 id="chat-camera-title">Take a photo</h2>
                <p>Point the camera at the screen or device. Only you can see this preview.</p>
              </div>
              <button type="button" className="chat-camera-close" aria-label="Close camera" onClick={closeCamera}>
                <i className="bi bi-x-lg" aria-hidden="true" />
              </button>
            </header>
            <div className="chat-camera-stage">
              <video ref={videoRef} playsInline muted aria-label="Camera preview" />
              {cameraStatus === "requesting" && (
                <div className="chat-camera-status" role="status">
                  <i className="bi bi-arrow-repeat is-spinning" aria-hidden="true" />
                  <span>Waiting for camera permission...</span>
                </div>
              )}
            </div>
            {cameraError && <p className="chat-camera-error" role="alert">{cameraError}</p>}
            <div className="chat-camera-actions">
              {cameraStatus === "error" ? (
                <>
                  <button type="button" className="btn btn-primary" onClick={() => requestCamera()}>
                    Try again
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={() => {
                      closeCamera();
                      imageInputRef.current?.click();
                    }}
                  >
                    Upload Image
                  </button>
                  <button type="button" className="btn btn-ghost" onClick={closeCamera}>Cancel</button>
                </>
              ) : (
                <>
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={cameraStatus !== "ready"}
                    onClick={capturePhoto}
                  >
                    <i className="bi bi-camera" aria-hidden="true" /> Capture photo
                  </button>
                  <button type="button" className="btn btn-ghost" onClick={closeCamera}>Cancel</button>
                </>
              )}
            </div>
          </section>
        </div>,
        document.body,
      )}
    </section>
  );
}

if (root) createRoot(root).render(<AppShell />);

const chatWelcomeRoot = document.getElementById("chat-welcome");
if (chatWelcomeRoot) createRoot(chatWelcomeRoot).render(<ChatWelcome />);

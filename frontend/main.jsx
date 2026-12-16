import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { createRoot } from "react-dom/client";
import { ApiError, apiRequest, postForm } from "./api";
import "./shell.css";

const root = document.getElementById("react-shell");
const propsNode = document.getElementById("app-shell-props");
const props = propsNode ? JSON.parse(propsNode.textContent || "{}") : {};
const urls = props.urls || {};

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
  const chatMenuRef = useRef(null);
  const chatMenuTriggerRef = useRef(null);
  const deleteDialogRef = useRef(null);
  const searchRequestRef = useRef(0);
  const endpoint = props.endpoint || "";
  const isAdmin = Boolean(props.admin);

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
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [chatMenu]);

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
      <header className="app-mobilebar">
        <button className="app-menu-button" type="button" aria-label={open ? labels.closeMenu || "Close menu" : labels.openMenu || "Open menu"} aria-expanded={open} aria-controls="primary-navigation" onClick={() => setOpen(!open)}>
          <i className={"bi " + (open ? "bi-x-lg" : "bi-list")} aria-hidden="true" />
        </button>
        <a className="app-brand app-brand-mobile" href={brandHref} aria-label="alalAI home">
          <img className="app-brand-logo" src="/static/images/alalai-logo.png" alt="" />
          <span className="app-brand-word">alal<span>AI</span></span>
        </a>
        {props.authenticated && <span className="app-mobile-user" aria-label={props.name}>{(props.name || "U").slice(0, 1).toUpperCase()}</span>}
      </header>
      {open && <button className="app-drawer-backdrop" type="button" aria-label={labels.closeMenu || "Close menu"} onClick={() => setOpen(false)} />}
      <aside id="primary-navigation" className={"app-sidebar" + (isAdmin ? " app-sidebar-admin" : "") + (open ? " is-open" : "") + (collapsed ? " is-collapsed" : "")} aria-label={labels.primaryNavigation || "Primary navigation"}>
        <div className="app-sidebar-brand">
          <a className="app-brand" href={brandHref} aria-label="alalAI home">
            <img className="app-brand-logo" src="/static/images/alalai-logo.png" alt="" />
            <span className="app-brand-word">alal<span>AI</span></span>
          </a>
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
        {isAdmin ? (
          <div className="app-admin-badge"><i className="bi bi-shield-lock" aria-hidden="true" /><span>{labels.adminConsole || "Admin console"}</span></div>
        ) : (
          <a className="app-new-chat" href={urls.home || "/"} aria-label={labels.newChat || "New chat"} title={collapsed ? (labels.newChat || "New chat") : undefined} onClick={() => setOpen(false)}>
            <i className="bi bi-plus-lg" aria-hidden="true" /><span>{labels.newChat || "New chat"}</span>
          </a>
        )}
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
        <div className="app-account">
          <a className="app-account-profile" href={urls.password || "/account/password"} aria-label={props.name || labels.account || "Account settings"} title={collapsed ? (props.name || labels.account || "Account settings") : undefined}>
            <span className="app-avatar">{(props.name || "U").slice(0, 1).toUpperCase()}</span>
            <span className="app-account-name">{props.name || labels.account || "Account"}<small>{isAdmin ? (labels.adminAccount || "Administrator") : (labels.account || "Account settings")}</small></span>
          </a>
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

function inferKind(text) {
  const value = text.toLowerCase();
  if (/\b(router|modem|wi-?fi|ethernet|access point)\b/.test(value)) return "router";
  if (/\b(desktop|tower|workstation|cpu)\b/.test(value)) return "desktop";
  if (/\b(laptop|notebook|macbook|chromebook)\b/.test(value)) return "laptop";
  return "";
}

function inferBrand(text) {
  const brands = [
    "Dynabook", "Microsoft Surface", "Lenovo", "Samsung", "Huawei", "Xiaomi",
    "MacBook", "Dell", "Apple", "ASUS", "Acer", "MSI", "HP",
  ];
  const value = text.toLowerCase();
  const match = brands.find((brand) => value.includes(brand.toLowerCase()));
  return match || "General";
}

function outOfScope(text) {
  const value = text.toLowerCase();
  if (/\b(phone|smartphone|android|iphone|ios|ipad|printer|inkjet|laser printer)\b/.test(value)) return true;
  if (/\b(weather|sports|football|basketball|movie|music|recipe|cooking|politics|dating|love advice|coding homework|school essay)\b/.test(value)) return true;
  return false;
}

function ChatWelcome() {
  const [message, setMessage] = useState("");
  const [notice, setNotice] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [speechAvailable, setSpeechAvailable] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState("");
  const [voiceStatusError, setVoiceStatusError] = useState(false);
  const textareaRef = useRef(null);
  const recognitionConstructorRef = useRef(null);
  const recognitionRef = useRef(null);
  const chatPropsNode = document.getElementById("chat-welcome-props");
  const chatProps = chatPropsNode ? JSON.parse(chatPropsNode.textContent || "{}") : {};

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

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    const maxHeight = 160;
    textarea.style.height = "auto";
    textarea.style.height = Math.min(textarea.scrollHeight, maxHeight) + "px";
    textarea.style.overflowY = textarea.scrollHeight > maxHeight ? "auto" : "hidden";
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
        ? (chatProps.permissionDeniedMessage || "Microphone access was denied. You can type the problem instead.")
        : (chatProps.speechErrorMessage || "Speech input failed. Please type the problem instead."));
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    const text = message.trim();
    if (submitting) return;
    if (!text) {
      setVoiceStatus("");
      setNotice("Describe the device problem you need help with.");
      textareaRef.current?.focus();
      return;
    }
    if (outOfScope(text)) {
      setVoiceStatus("");
      setNotice("I can help with desktop PCs, laptops, smartphones, printers, and connected Wi-Fi devices. This version has limited support for smartphones and printers, so please use a supported device issue or check an existing device report.");
      return;
    }
    setSubmitting(true);
    setNotice("Starting troubleshooting...");
    setVoiceStatus("");
    recognitionRef.current?.abort();
    recognitionRef.current = null;
    setListening(false);
    try {
      const { response } = await postForm(chatProps.troubleshootUrl || "/troubleshoot", event.currentTarget);
      window.location.assign(response.url);
    } catch (error) {
      setNotice(error instanceof ApiError ? error.message : "Unable to start troubleshooting.");
      setSubmitting(false);
    }
  };

  const micLabel = listening
    ? (chatProps.stopRecordingLabel || "Stop voice input")
    : (chatProps.micLabel || "Use microphone to describe the problem");

  return (
    <section className="chat-welcome" aria-labelledby="chat-welcome-title">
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
      <form className="chat-welcome-composer" action={chatProps.troubleshootUrl || "/troubleshoot"} method="post" onSubmit={submit}>
        <input type="hidden" name="csrf_token" value={props.csrfToken || ""} />
        <input type="hidden" name="intake_version" value="conversation-v1" />
        <input type="hidden" name="device_kind" value={inferKind(message)} />
        <input type="hidden" name="device_brand" value={inferBrand(message)} />
        <input type="hidden" name="device_model" value="Not provided" />
        <label className="visually-hidden" htmlFor="chat-welcome-message">Describe the device problem</label>
        <textarea
          ref={textareaRef}
          id="chat-welcome-message"
          name="problem"
          rows="2"
          maxLength="1000"
          value={message}
          onChange={(event) => {
            setMessage(event.target.value);
            if (notice) setNotice("");
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              event.currentTarget.form?.requestSubmit();
            }
          }}
          placeholder="Describe the problem with your device..."
          aria-describedby={[notice && "chat-welcome-notice", voiceStatus && "chat-welcome-voice-status"].filter(Boolean).join(" ") || undefined}
        />
        <div className="chat-welcome-actions">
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
          <button type="submit" className="chat-welcome-send" aria-label="Send message" title="Send" disabled={submitting}>
            <i className={"bi " + (submitting ? "bi-arrow-repeat" : "bi-arrow-up")} aria-hidden="true" />
          </button>
        </div>
      </form>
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
    </section>
  );
}

if (root) createRoot(root).render(<AppShell />);

const chatWelcomeRoot = document.getElementById("chat-welcome");
if (chatWelcomeRoot) createRoot(chatWelcomeRoot).render(<ChatWelcome />);

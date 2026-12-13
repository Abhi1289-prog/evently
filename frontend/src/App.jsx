import React, { useEffect, useState } from "react";
import {
  CalendarDays,
  LogOut,
  MapPin,
  Plus,
  Search,
  ShieldCheck,
  Sparkles,
  Ticket,
  X,
} from "lucide-react";
import { api, clearToken, getToken, setToken } from "./api";

const money = (v) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(v));

const BASE_CATEGORIES = [
  "concert",
  "conference",
  "sports",
  "theatre",
  "comedy",
  "workshop",
  "festival",
];

const normalizeCategory = (value) => value.trim().replace(/\s+/g, " ").toLowerCase();
const formatCategory = (value) =>
  value ? value.charAt(0).toUpperCase() + value.slice(1) : "";

const emptyEvent = {
  event_code: "",
  name: "",
  venue: "",
  category: "concert",
  date_time: "",
  ticket_price: "499",
  seats_available: 100,
  description: "",
};

const emptyFilters = {
  name: "",
  venue: "",
  category: "",
  start_date: "",
  end_date: "",
  min_price: "",
  max_price: "",
};

export default function App() {
  const [user, setUser] = useState(null);
  const [events, setEvents] = useState([]);
  const [loadingEvents, setLoadingEvents] = useState(false);
  const [categoryOptions, setCategoryOptions] = useState(BASE_CATEGORIES);
  const [bookings, setBookings] = useState([]);
  const [loadingBookings, setLoadingBookings] = useState(false);
  const [page, setPage] = useState("events");
  const [query, setQuery] = useState(emptyFilters);

  const [authMode, setAuthMode] = useState("login");
  const [auth, setAuth] = useState({ name: "", email: "", password: "" });
  const [busy, setBusy] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);

  const [modal, setModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [eventForm, setEventForm] = useState(emptyEvent);
  const [customCategory, setCustomCategory] = useState(false);

  const [detailsTarget, setDetailsTarget] = useState(null);
  const [ticketDialog, setTicketDialog] = useState(null);
  const [ticketCount, setTicketCount] = useState(1);
  const [dialog, setDialog] = useState(null);
  const [cancelBookingTarget, setCancelBookingTarget] = useState(null);
  const [cancelCount, setCancelCount] = useState(1);
  const [addSeatsTarget, setAddSeatsTarget] = useState(null);
  const [seatsToAdd, setSeatsToAdd] = useState(1);
  const [deleteTarget, setDeleteTarget] = useState(null);

  async function loadEvents() {
    setLoadingEvents(true);
    try {
      const rawParams = {};
      if (query.name.trim()) rawParams.name = query.name.trim();
      if (query.venue.trim()) rawParams.venue = query.venue.trim();
      if (query.category) rawParams.category = normalizeCategory(query.category);
      if (query.start_date) rawParams.start_date = new Date(query.start_date).toISOString();
      if (query.end_date) rawParams.end_date = new Date(query.end_date).toISOString();
      if (query.min_price !== "") rawParams.min_price = query.min_price;
      if (query.max_price !== "") rawParams.max_price = query.max_price;

      const params = new URLSearchParams(rawParams);
      const data = await api(`/events/search?${params.toString()}`);
      setEvents(data);
    } catch (e) {
      setDialog({ title: "Could not load events", message: e.message, kind: "error" });
    } finally {
      setLoadingEvents(false);
    }
  }

  async function loadCategories() {
    try {
      const backendCategories = await api("/events/categories");
      const merged = [
        ...new Set(
          [...BASE_CATEGORIES, ...backendCategories]
            .map((v) => normalizeCategory(String(v)))
            .filter(Boolean)
        ),
      ].sort((a, b) => a.localeCompare(b));
      setCategoryOptions(merged);
    } catch (e) {
      setDialog({ title: "Could not load categories", message: e.message, kind: "error" });
    }
  }

  async function loadMe() {
    if (!getToken()) return;
    try {
      setUser(await api("/auth/me"));
    } catch {
      clearToken();
      setUser(null);
    }
  }

  async function loadBookings() {
    setLoadingBookings(true);
    try {
      setBookings(await api("/bookings/me"));
    } catch (e) {
      setDialog({ title: "Could not load bookings", message: e.message, kind: "error" });
    } finally {
      setLoadingBookings(false);
    }
  }

  useEffect(() => {
    loadMe();
  }, []);

  useEffect(() => {
    if (user) {
      loadEvents();
      loadBookings();
      loadCategories();
    } else {
      setEvents([]);
      setCategoryOptions(BASE_CATEGORIES);
    }
  }, [user]);

  useEffect(() => {
    if (user) {
      loadEvents();
    }
  }, [
    query.name,
    query.venue,
    query.category,
    query.start_date,
    query.end_date,
    query.min_price,
    query.max_price,
  ]);

  useEffect(() => {
    function handleKeyDown(e) {
      if (e.key !== "Escape" || actionBusy) return;
      if (dialog) setDialog(null);
      else if (ticketDialog) setTicketDialog(null);
      else if (cancelBookingTarget) setCancelBookingTarget(null);
      else if (addSeatsTarget) setAddSeatsTarget(null);
      else if (deleteTarget) setDeleteTarget(null);
      else if (detailsTarget) setDetailsTarget(null);
      else if (modal) {
        setModal(false);
        setEditingId(null);
        setEventForm(emptyEvent);
        setCustomCategory(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [
    actionBusy,
    dialog,
    ticketDialog,
    cancelBookingTarget,
    addSeatsTarget,
    deleteTarget,
    detailsTarget,
    modal,
  ]);

  async function submitAuth(e) {
    e.preventDefault();
    if (busy) return;
    setDialog(null);
    setBusy(true);
    try {
      if (authMode === "register") {
        await api("/auth/register", { method: "POST", body: JSON.stringify(auth) });
      }
      const result = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: auth.email, password: auth.password }),
      });
      setToken(result.access_token);
      setUser(result.user);
      setAuth({ name: "", email: "", password: "" });
    } catch (e) {
      setDialog({ title: "Authentication error", message: e.message, kind: "error" });
    } finally {
      setBusy(false);
    }
  }

  function openBookDialog(event) {
    setDetailsTarget(null);
    setTicketCount(1);
    setTicketDialog(event);
  }

  async function book(event) {
    if (actionBusy) return;
    const count = Number(ticketCount);
    if (!Number.isInteger(count) || count < 1 || count > event.seats_available) {
      setDialog({
        title: "Invalid ticket quantity",
        message: `Choose a whole number between 1 and ${event.seats_available} tickets.`,
        kind: "error",
      });
      return;
    }

    setActionBusy(true);
    try {
      const result = await api(`/events/${event.id}/book`, {
        method: "POST",
        body: JSON.stringify({ tickets: count }),
      });
      setTicketDialog(null);
      await Promise.all([loadEvents(), loadBookings()]);
      setDialog({
        title: "Booking confirmed!",
        message: `${event.name} · ${result.tickets} ticket(s) at ${money(result.unit_ticket_price)} each. Total: ${money(result.total_price)}.`,
        kind: "success",
      });
    } catch (e) {
      setDialog({ title: "Booking unsuccessful", message: e.message, kind: "error" });
    } finally {
      setActionBusy(false);
    }
  }

  function openCancelDialog(booking) {
    setCancelBookingTarget(booking);
    setCancelCount(1);
  }

  async function cancelBooking(overrideCount) {
    if (actionBusy || !cancelBookingTarget) return;
    const booking = cancelBookingTarget;
    const remaining = booking.tickets - (booking.cancelled_tickets || 0);
    const count = Number(overrideCount ?? cancelCount);

    if (!Number.isInteger(count) || count < 1 || count > remaining) {
      setDialog({
        title: "Invalid ticket quantity",
        message: `Choose a whole number between 1 and ${remaining}.`,
        kind: "error",
      });
      return;
    }

    setActionBusy(true);
    try {
      const result = await api(`/bookings/${booking.id}/cancel`, {
        method: "POST",
        body: JSON.stringify({ tickets: count }),
      });
      const updatedRemaining = result.tickets - result.cancelled_tickets;
      setCancelBookingTarget(null);
      await Promise.all([loadBookings(), loadEvents()]);
      setDialog({
        title: "Cancellation successful",
        message: `${count} ticket(s) cancelled for ${booking.event_name}. ${updatedRemaining} ticket(s) remain in this booking.`,
        kind: "success",
      });
    } catch (e) {
      setDialog({ title: "Cancellation unsuccessful", message: e.message, kind: "error" });
    } finally {
      setActionBusy(false);
    }
  }

  async function saveEvent(e) {
    e.preventDefault();
    if (actionBusy) return;

    const normalizedCat = normalizeCategory(eventForm.category || "");
    if (normalizedCat.length < 2) {
      setDialog({
        title: "Invalid category",
        message: "Category must be at least 2 characters.",
        kind: "error",
      });
      return;
    }

    const parsedDate = new Date(eventForm.date_time);
    if (Number.isNaN(parsedDate.getTime()) || parsedDate <= new Date()) {
      setDialog({
        title: "Invalid event date",
        message: "Please choose a valid future date and time.",
        kind: "error",
      });
      return;
    }

    setActionBusy(true);
    try {
      const payload = {
        ...eventForm,
        event_code: eventForm.event_code.trim(),
        name: eventForm.name.trim(),
        venue: eventForm.venue.trim(),
        category: normalizedCat,
        date_time: parsedDate.toISOString(),
        seats_available: Number(eventForm.seats_available),
        ticket_price: String(eventForm.ticket_price),
      };
      const wasEditing = Boolean(editingId);
      const savedName = payload.name;

      if (editingId) {
        await api(`/events/${editingId}`, { method: "PUT", body: JSON.stringify(payload) });
      } else {
        await api("/events", { method: "POST", body: JSON.stringify(payload) });
      }

      setModal(false);
      setEditingId(null);
      setEventForm(emptyEvent);
      setCustomCategory(false);
      await Promise.all([loadEvents(), loadCategories()]);
      setDialog({
        title: wasEditing ? "Event updated" : "Event created",
        message: `${savedName} has been ${wasEditing ? "updated" : "created"} successfully.`,
        kind: "success",
      });
    } catch (e) {
      setDialog({ title: "Could not save event", message: e.message, kind: "error" });
    } finally {
      setActionBusy(false);
    }
  }

  function openAddSeatsDialog(event) {
    setAddSeatsTarget(event);
    setSeatsToAdd(1);
  }

  async function confirmAddSeats() {
    if (actionBusy || !addSeatsTarget) return;
    const seats = Number(seatsToAdd);
    if (!Number.isInteger(seats) || seats < 1) {
      setDialog({
        title: "Invalid seat quantity",
        message: "Enter a whole number greater than zero.",
        kind: "error",
      });
      return;
    }

    setActionBusy(true);
    try {
      const eventName = addSeatsTarget.name;
      await api(`/events/${addSeatsTarget.id}/add-seats`, {
        method: "POST",
        body: JSON.stringify({ seats }),
      });
      setAddSeatsTarget(null);
      await loadEvents();
      setDialog({
        title: "Seats added",
        message: `${seats} seats were added to ${eventName}.`,
        kind: "success",
      });
    } catch (e) {
      setDialog({ title: "Could not add seats", message: e.message, kind: "error" });
    } finally {
      setActionBusy(false);
    }
  }

  function editEvent(event) {
    const localDate = new Date(event.date_time);
    const localValue = new Date(localDate.getTime() - localDate.getTimezoneOffset() * 60000)
      .toISOString()
      .slice(0, 16);
    const normalizedCat = normalizeCategory(event.category);
    setEventForm({
      event_code: event.event_code,
      name: event.name,
      venue: event.venue,
      category: normalizedCat,
      date_time: localValue,
      ticket_price: String(event.ticket_price),
      seats_available: event.seats_available,
      description: event.description || "",
    });
    setEditingId(event.id);
    setCustomCategory(!categoryOptions.includes(normalizedCat));
    setModal(true);
  }

  async function confirmDeleteEvent() {
    if (actionBusy || !deleteTarget) return;
    setActionBusy(true);
    try {
      const targetName = deleteTarget.name;
      await api(`/events/${deleteTarget.id}`, { method: "DELETE" });
      setDeleteTarget(null);
      await Promise.all([loadEvents(), loadCategories()]);
      setDialog({
        title: "Event deleted",
        message: `${targetName} was deleted successfully.`,
        kind: "success",
      });
    } catch (e) {
      setDeleteTarget(null);
      setDialog({ title: "Could not delete event", message: e.message, kind: "error" });
    } finally {
      setActionBusy(false);
    }
  }

  function logout() {
    clearToken();
    setUser(null);
    setBookings([]);
    setPage("events");
  }

  if (!user) {
    return (
      <div className="auth-shell">
        <div className="auth-card">
          <div className="brand-mark">
            <Ticket />
          </div>
          <p className="eyebrow">YOUR NEXT EXPERIENCE</p>
          <h1>
            Find your <em>moment.</em>
          </h1>
          <p className="muted">Discover events, reserve your tickets, and make memories.</p>
          <form onSubmit={submitAuth} className="form-stack">
            {authMode === "register" && (
              <label>
                Full name
                <input
                  required
                  minLength="2"
                  value={auth.name}
                  onChange={(e) => setAuth({ ...auth, name: e.target.value })}
                  placeholder="Your name"
                />
              </label>
            )}
            <label>
              Email address
              <input
                type="email"
                required
                value={auth.email}
                onChange={(e) => setAuth({ ...auth, email: e.target.value })}
                placeholder="you@example.com"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                required
                minLength="8"
                value={auth.password}
                onChange={(e) => setAuth({ ...auth, password: e.target.value })}
                placeholder="At least 8 characters"
              />
            </label>
            <button className="primary full" disabled={busy}>
              {busy ? "Please wait..." : authMode === "login" ? "Sign in" : "Create account"}
            </button>
          </form>
          <p className="switch-auth">
            {authMode === "login" ? "New here?" : "Already have an account?"}{" "}
            <button
              type="button"
              onClick={() => {
                setAuthMode(authMode === "login" ? "register" : "login");
                setDialog(null);
              }}
            >
              {authMode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>
          <p className="tiny">
            Admin accounts are created securely by the backend administrator command.
          </p>
        </div>

        {dialog && (
          <div className="modal-backdrop dialog-backdrop">
            <div
              className="dialog-card"
              role="alertdialog"
              aria-modal="true"
              aria-labelledby="message-dialog-title"
            >
              <div className="dialog-icon error">!</div>
              <p className="eyebrow">PLEASE NOTE</p>
              <h2 id="message-dialog-title">{dialog.title}</h2>
              <p className="dialog-copy">{dialog.message}</p>
              <button className="primary full" onClick={() => setDialog(null)}>
                Got it
              </button>
            </div>
          </div>
        )}
      </div>
    );
  }

  const totalSeatsRemaining = events.reduce((sum, ev) => sum + (ev.seats_available || 0), 0);

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" onClick={() => setPage("events")}>
          <span className="brand-icon">
            <Ticket size={19} />
          </span>{" "}
          evently<span className="brand-dot">.</span>
        </a>
        <nav>
          <button
            className={page === "events" ? "active" : ""}
            onClick={() => setPage("events")}
          >
            Explore events
          </button>
          <button
            className={page === "bookings" ? "active" : ""}
            onClick={() => {
              setPage("bookings");
              loadBookings();
            }}
          >
            My bookings
          </button>
          {user.role === "admin" && (
            <button
              onClick={() => {
                setEditingId(null);
                setEventForm(emptyEvent);
                setCustomCategory(false);
                setModal(true);
              }}
            >
              <Plus size={15} /> Add event
            </button>
          )}
        </nav>
        <div className="profile">
          <span className="avatar">{user.name?.[0]?.toUpperCase()}</span>
          <span>{user.name}</span>
          {user.role === "admin" && <ShieldCheck size={15} aria-label="Administrator" />}
          <button className="icon-button" title="Log out" aria-label="Log out" onClick={logout}>
            <LogOut size={17} />
          </button>
        </div>
      </header>

      <main className="main">
        <section className="hero">
          <div>
            <p className="eyebrow">
              <Sparkles size={13} /> EXPERIENCES WORTH SHARING
            </p>
            <h1>
              Make room for
              <br />
              <em>something amazing.</em>
            </h1>
            <p>Find the events that move you. Your next great story starts here.</p>
          </div>
          <div className="hero-stamp">
            <Ticket size={27} />
            <span>
              LIVE
              <br />
              MORE
            </span>
          </div>
        </section>

        {user.role === "admin" && page === "events" && (
          <section className="admin-strip" aria-label="Admin summary">
            <div className="admin-stat">
              <div>
                <span>UPCOMING EVENTS</span>
                <br />
                <strong>{events.length}</strong>
              </div>
            </div>
            <div className="admin-stat">
              <div>
                <span>AVAILABLE SEATS</span>
                <br />
                <strong>{totalSeatsRemaining}</strong>
              </div>
            </div>
            <div className="admin-stat">
              <div>
                <span>CATEGORIES</span>
                <br />
                <strong>{categoryOptions.length}</strong>
              </div>
              <button
                className="primary"
                onClick={() => {
                  setEditingId(null);
                  setEventForm(emptyEvent);
                  setCustomCategory(false);
                  setModal(true);
                }}
              >
                + New event
              </button>
            </div>
          </section>
        )}

        {page === "events" ? (
          <>
            <section className="section-head">
              <div>
                <p className="eyebrow">CURATED FOR YOU</p>
                <h2>Upcoming events</h2>
              </div>
              <span className="result-count">
                {loadingEvents ? "Loading..." : `${events.length} events`}
              </span>
            </section>

            <div className="filters-wrap">
              <div className="filters">
                <div className="searchbox">
                  <Search size={17} />
                  <input
                    aria-label="Search events by name"
                    placeholder="Search events..."
                    value={query.name}
                    onChange={(e) => setQuery({ ...query, name: e.target.value })}
                  />
                </div>
                <input
                  aria-label="Filter by venue"
                  placeholder="Venue"
                  value={query.venue}
                  onChange={(e) => setQuery({ ...query, venue: e.target.value })}
                />
                <select
                  aria-label="Filter by category"
                  value={query.category}
                  onChange={(e) => setQuery({ ...query, category: e.target.value })}
                >
                  <option value="">All categories</option>
                  {categoryOptions.map((c) => (
                    <option key={c} value={c}>
                      {formatCategory(c)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="filters-secondary">
                <label className="filter-field">
                  From date
                  <input
                    type="datetime-local"
                    aria-label="From date"
                    value={query.start_date}
                    onChange={(e) => setQuery({ ...query, start_date: e.target.value })}
                  />
                </label>
                <label className="filter-field">
                  To date
                  <input
                    type="datetime-local"
                    aria-label="To date"
                    value={query.end_date}
                    onChange={(e) => setQuery({ ...query, end_date: e.target.value })}
                  />
                </label>
                <label className="filter-field">
                  Min price (₹)
                  <input
                    type="number"
                    min="0"
                    step="1"
                    placeholder="0"
                    aria-label="Minimum price"
                    value={query.min_price}
                    onChange={(e) => setQuery({ ...query, min_price: e.target.value })}
                  />
                </label>
                <label className="filter-field">
                  Max price (₹)
                  <input
                    type="number"
                    min="0"
                    step="1"
                    placeholder="Any"
                    aria-label="Maximum price"
                    value={query.max_price}
                    onChange={(e) => setQuery({ ...query, max_price: e.target.value })}
                  />
                </label>
                <button
                  type="button"
                  className="outline"
                  onClick={() => setQuery(emptyFilters)}
                >
                  Clear filters
                </button>
              </div>
            </div>

            <div className="event-grid">
              {events.map((event, i) => (
                <article className="event-card" key={event.id}>
                  <div
                    className={`event-art art-${i % 4}`}
                    onClick={() => setDetailsTarget(event)}
                  >
                    <span>{formatCategory(event.category)}</span>
                    <div className="art-symbol">{["✳", "♫", "◈", "✦"][i % 4]}</div>
                    <small>EVENTLY / {event.event_code}</small>
                  </div>
                  <div className="event-content">
                    <div className="date-line">
                      <CalendarDays size={14} />
                      {new Date(event.date_time).toLocaleString([], {
                        dateStyle: "medium",
                        timeStyle: "short",
                      })}
                    </div>
                    <h3 onClick={() => setDetailsTarget(event)}>{event.name}</h3>
                    <p className="venue-line">
                      <MapPin size={14} />
                      {event.venue}
                    </p>
                    <p className="event-desc">
                      {event.description || "An experience you won't want to miss."}
                    </p>
                    <div className="event-footer">
                      <div>
                        <strong>{money(event.ticket_price)}</strong>
                        <small>
                          {event.seats_available} of {event.total_seats ?? event.seats_available}{" "}
                          tickets left
                        </small>
                      </div>
                      <button
                        className="primary"
                        disabled={
                          event.seats_available < 1 || new Date(event.date_time) <= new Date()
                        }
                        onClick={() => openBookDialog(event)}
                      >
                        {event.seats_available < 1 ? "Sold out" : "Book tickets"}
                      </button>
                    </div>
                    {user.role === "admin" && (
                      <div className="admin-actions">
                        <button onClick={() => editEvent(event)}>Edit event</button>
                        <button onClick={() => openAddSeatsDialog(event)}>+ Add seats</button>
                        <button onClick={() => setDeleteTarget(event)}>Delete event</button>
                      </div>
                    )}
                  </div>
                </article>
              ))}
            </div>

            {!loadingEvents && events.length === 0 && (
              <div className="empty">
                <Ticket size={28} />
                <h3>No upcoming events found</h3>
                <p>Try changing your search filters.</p>
              </div>
            )}
          </>
        ) : (
          <>
            <section className="section-head">
              <div>
                <p className="eyebrow">YOUR PLANS</p>
                <h2>My bookings</h2>
              </div>
              <span className="result-count">
                {loadingBookings ? "Loading..." : `${bookings.length} bookings`}
              </span>
            </section>
            <div className="booking-list">
              {bookings.map((b) => {
                const remaining = b.remaining_tickets ?? b.tickets - (b.cancelled_tickets || 0);
                const statusClass =
                  b.status === "cancelled"
                    ? "cancelled"
                    : b.cancelled_tickets > 0
                    ? "partial"
                    : "confirmed";
                const statusLabel =
                  b.status === "cancelled"
                    ? "Cancelled"
                    : b.cancelled_tickets > 0
                    ? "Partially cancelled"
                    : "Confirmed";

                return (
                  <article className="booking-row" key={b.id}>
                    <div className="booking-ticket">
                      <Ticket />
                      <span>#{String(b.id).padStart(5, "0")}</span>
                    </div>
                    <div className="booking-info">
                      <h3>{b.event_name}</h3>
                      <p>
                        <CalendarDays size={14} />
                        {new Date(b.event_date_time).toLocaleString([], {
                          dateStyle: "medium",
                          timeStyle: "short",
                        })}
                      </p>
                      <p>
                        {remaining} of {b.tickets} ticket(s) remaining
                        {b.cancelled_tickets > 0 ? ` · ${b.cancelled_tickets} cancelled` : ""} ·{" "}
                        {money(b.unit_ticket_price)} / ticket · Booked{" "}
                        {new Date(b.booked_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="booking-total">
                      <strong>{money(b.total_price)}</strong>
                      <span className={`status ${statusClass}`}>{statusLabel}</span>
                    </div>
                    <div>
                      {b.status === "confirmed" &&
                        remaining > 0 &&
                        new Date(b.event_date_time) > new Date() && (
                          <button
                            className="outline danger"
                            onClick={() => openCancelDialog(b)}
                          >
                            Cancel
                          </button>
                        )}
                    </div>
                  </article>
                );
              })}
            </div>
            {!loadingBookings && bookings.length === 0 && (
              <div className="empty">
                <Ticket size={28} />
                <h3>Your story starts here</h3>
                <p>You haven't booked any events yet.</p>
                <button className="primary" onClick={() => setPage("events")}>
                  Explore events
                </button>
              </div>
            )}
          </>
        )}
      </main>

      <footer>
        <span>
          evently<span className="brand-dot">.</span>
        </span>
        <span>Find your moment. © {new Date().getFullYear()}</span>
      </footer>

      {detailsTarget && (
        <div className="modal-backdrop dialog-backdrop">
          <div
            className="dialog-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="details-dialog-title"
          >
            <div className="dialog-icon">
              <Ticket />
            </div>
            <p className="eyebrow">EVENT DETAILS · {detailsTarget.event_code}</p>
            <h2 id="details-dialog-title">{detailsTarget.name}</h2>
            <p className="dialog-copy">
              <strong>Category:</strong> {formatCategory(detailsTarget.category)}
              <br />
              <strong>Venue:</strong> {detailsTarget.venue}
              <br />
              <strong>Date & time:</strong>{" "}
              {new Date(detailsTarget.date_time).toLocaleString([], {
                dateStyle: "medium",
                timeStyle: "short",
              })}
              <br />
              <strong>Availability:</strong> {detailsTarget.seats_available} of{" "}
              {detailsTarget.total_seats ?? detailsTarget.seats_available} seats left
            </p>
            <p className="dialog-copy">
              {detailsTarget.description || "An experience you won't want to miss."}
            </p>
            <div className="dialog-total">
              <span>Ticket price</span>
              <strong>{money(detailsTarget.ticket_price)}</strong>
            </div>
            <div className="dialog-actions">
              <button className="outline" onClick={() => setDetailsTarget(null)}>
                Close
              </button>
              <button
                className="primary"
                disabled={
                  detailsTarget.seats_available < 1 ||
                  new Date(detailsTarget.date_time) <= new Date()
                }
                onClick={() => openBookDialog(detailsTarget)}
              >
                Book tickets
              </button>
            </div>
          </div>
        </div>
      )}

      {ticketDialog && (
        <div className="modal-backdrop dialog-backdrop">
          <div
            className="dialog-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="book-dialog-title"
          >
            <div className="dialog-icon">
              <Ticket />
            </div>
            <p className="eyebrow">RESERVE YOUR EXPERIENCE</p>
            <h2 id="book-dialog-title">Book tickets</h2>
            <p className="dialog-copy">
              {ticketDialog.name} · {money(ticketDialog.ticket_price)} per ticket
            </p>
            <label>
              Number of tickets
              <input
                type="number"
                min="1"
                max={ticketDialog.seats_available}
                value={ticketCount}
                onChange={(e) => setTicketCount(e.target.value)}
              />
            </label>
            <p className="dialog-total">
              Total <strong>{money(Number(ticketCount || 0) * Number(ticketDialog.ticket_price))}</strong>
            </p>
            <div className="dialog-actions">
              <button
                className="outline"
                disabled={actionBusy}
                onClick={() => setTicketDialog(null)}
              >
                Go back
              </button>
              <button
                className="primary"
                disabled={actionBusy}
                onClick={() => book(ticketDialog)}
              >
                {actionBusy ? "Booking..." : "Confirm booking"}
              </button>
            </div>
          </div>
        </div>
      )}

      {cancelBookingTarget && (
        <div className="modal-backdrop dialog-backdrop">
          <div
            className="dialog-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="cancel-dialog-title"
          >
            <div className="dialog-icon">
              <X />
            </div>
            <p className="eyebrow">MANAGE YOUR BOOKING</p>
            <h2 id="cancel-dialog-title">Cancel tickets</h2>
            <p className="dialog-copy">
              {cancelBookingTarget.event_name} ·{" "}
              {cancelBookingTarget.tickets - (cancelBookingTarget.cancelled_tickets || 0)}{" "}
              ticket(s) remaining
            </p>
            <label>
              Number of tickets to cancel
              <input
                type="number"
                min="1"
                max={cancelBookingTarget.tickets - (cancelBookingTarget.cancelled_tickets || 0)}
                value={cancelCount}
                onChange={(e) => setCancelCount(e.target.value)}
              />
            </label>
            <div className="dialog-actions">
              <button
                className="outline"
                disabled={actionBusy}
                onClick={() => setCancelBookingTarget(null)}
              >
                Keep tickets
              </button>
              <button
                className="outline danger"
                disabled={actionBusy}
                onClick={() => {
                  const allRemaining =
                    cancelBookingTarget.tickets - (cancelBookingTarget.cancelled_tickets || 0);
                  setCancelCount(String(allRemaining));
                  cancelBooking(allRemaining);
                }}
              >
                Cancel All
              </button>
              <button
                className="primary danger-fill"
                disabled={actionBusy}
                onClick={() => cancelBooking()}
              >
                {actionBusy ? "Cancelling..." : "Confirm cancellation"}
              </button>
            </div>
          </div>
        </div>
      )}

      {addSeatsTarget && (
        <div className="modal-backdrop dialog-backdrop">
          <div
            className="dialog-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="seats-dialog-title"
          >
            <div className="dialog-icon">
              <Plus />
            </div>
            <p className="eyebrow">INVENTORY MANAGEMENT</p>
            <h2 id="seats-dialog-title">Add available seats</h2>
            <p className="dialog-copy">
              {addSeatsTarget.name} currently has {addSeatsTarget.seats_available} available seats.
            </p>
            <label>
              Number of seats to add
              <input
                type="number"
                min="1"
                step="1"
                value={seatsToAdd}
                onChange={(e) => setSeatsToAdd(e.target.value)}
              />
            </label>
            <div className="dialog-actions">
              <button
                className="outline"
                disabled={actionBusy}
                onClick={() => setAddSeatsTarget(null)}
              >
                Cancel
              </button>
              <button
                className="primary"
                disabled={actionBusy}
                onClick={confirmAddSeats}
              >
                {actionBusy ? "Adding..." : "Add seats"}
              </button>
            </div>
          </div>
        </div>
      )}

      {deleteTarget && (
        <div className="modal-backdrop dialog-backdrop">
          <div
            className="dialog-card"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-dialog-title"
          >
            <div className="dialog-icon error">
              <X />
            </div>
            <p className="eyebrow">ADMIN CONSOLE</p>
            <h2 id="delete-dialog-title">Delete this event?</h2>
            <p className="dialog-copy">
              You are about to delete <strong>{deleteTarget.name}</strong>. This action cannot be
              undone.
            </p>
            <div className="dialog-actions">
              <button
                className="outline"
                disabled={actionBusy}
                onClick={() => setDeleteTarget(null)}
              >
                Keep event
              </button>
              <button
                className="primary danger-fill"
                disabled={actionBusy}
                onClick={confirmDeleteEvent}
              >
                {actionBusy ? "Deleting..." : "Delete event"}
              </button>
            </div>
          </div>
        </div>
      )}

      {modal && (
        <div className="modal-backdrop event-modal-backdrop">
          <form className="modal" onSubmit={saveEvent}>
            <div className="modal-head">
              <div>
                <p className="eyebrow">ADMIN CONSOLE</p>
                <h2>{editingId ? "Update event" : "Create an event"}</h2>
              </div>
              <button
                type="button"
                className="icon-button"
                aria-label="Close event form"
                disabled={actionBusy}
                onClick={() => {
                  setModal(false);
                  setEditingId(null);
                  setEventForm(emptyEvent);
                  setCustomCategory(false);
                }}
              >
                <X />
              </button>
            </div>
            <div className="modal-grid">
              {[
                ["event_code", "Event code"],
                ["name", "Event name"],
                ["venue", "Venue"],
                ["date_time", "Date & time"],
                ["ticket_price", "Ticket price"],
                ["seats_available", "Available tickets"],
              ].map(([key, label]) => (
                <label key={key}>
                  {label}
                  <input
                    required
                    type={
                      key === "date_time"
                        ? "datetime-local"
                        : key === "ticket_price" || key === "seats_available"
                        ? "number"
                        : "text"
                    }
                    step={key === "ticket_price" ? "0.01" : undefined}
                    min={key === "ticket_price" || key === "seats_available" ? "0" : undefined}
                    value={eventForm[key]}
                    onChange={(e) => setEventForm({ ...eventForm, [key]: e.target.value })}
                  />
                </label>
              ))}
            </div>
            <label>
              Category
              <select
                value={
                  customCategory
                    ? "__custom__"
                    : categoryOptions.includes(normalizeCategory(eventForm.category || ""))
                    ? normalizeCategory(eventForm.category || "")
                    : "__custom__"
                }
                onChange={(e) => {
                  if (e.target.value === "__custom__") {
                    setCustomCategory(true);
                    setEventForm({
                      ...eventForm,
                      category: categoryOptions.includes(normalizeCategory(eventForm.category))
                        ? ""
                        : eventForm.category,
                    });
                  } else {
                    setCustomCategory(false);
                    setEventForm({ ...eventForm, category: e.target.value });
                  }
                }}
              >
                {categoryOptions.map((category) => (
                  <option key={category} value={category}>
                    {formatCategory(category)}
                  </option>
                ))}
                <option value="__custom__">+ Add your own category</option>
              </select>
            </label>
            {(customCategory ||
              !categoryOptions.includes(normalizeCategory(eventForm.category || ""))) && (
              <label>
                Custom category
                <input
                  required
                  minLength="2"
                  maxLength="50"
                  value={eventForm.category}
                  onChange={(e) => setEventForm({ ...eventForm, category: e.target.value })}
                  placeholder="Enter category"
                />
              </label>
            )}
            <label>
              Description
              <textarea
                value={eventForm.description}
                onChange={(e) => setEventForm({ ...eventForm, description: e.target.value })}
              />
            </label>
            <button className="primary full" disabled={actionBusy}>
              {actionBusy
                ? "Saving..."
                : editingId
                ? "Save changes"
                : "Create event"}
            </button>
          </form>
        </div>
      )}

      {dialog && (
        <div className="modal-backdrop dialog-backdrop">
          <div
            className="dialog-card"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="message-dialog-title"
          >
            <div className={`dialog-icon ${dialog.kind}`}>
              <span>{dialog.kind === "success" ? "✓" : "!"}</span>
            </div>
            <p className="eyebrow">{dialog.kind === "success" ? "ALL SET" : "PLEASE NOTE"}</p>
            <h2 id="message-dialog-title">{dialog.title}</h2>
            <p className="dialog-copy">{dialog.message}</p>
            <div className="dialog-actions">
              <button className="primary" onClick={() => setDialog(null)}>
                Got it
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

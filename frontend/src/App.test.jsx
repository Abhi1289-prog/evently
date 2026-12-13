import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import App from "./App";

describe("Evently App", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders sign-in screen when unauthenticated", () => {
    render(<App />);
    expect(screen.getByText(/Find your/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Sign in/i })).toBeInTheDocument();
  });

  it("displays dynamic categories and partial cancellation UI for authenticated user", async () => {
    localStorage.setItem("access_token", "fake-jwt");
    const futureDate = new Date(Date.now() + 86400000).toISOString();

    vi.spyOn(globalThis, "fetch").mockImplementation(async (url) => {
      const path = String(url);
      if (path.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({ id: 1, name: "Jane", email: "jane@test.com", role: "user" }),
          { status: 200 }
        );
      }
      if (path.includes("/events/categories")) {
        return new Response(JSON.stringify(["concert", "standup"]), { status: 200 });
      }
      if (path.includes("/events/search")) {
        return new Response(
          JSON.stringify([
            {
              id: 10,
              event_code: "ST-1",
              name: "Comedy Night",
              venue: "Bangalore",
              category: "standup",
              date_time: futureDate,
              ticket_price: "699.00",
              total_seats: 20,
              seats_available: 15,
              description: "Standup special",
            },
          ]),
          { status: 200 }
        );
      }
      if (path.endsWith("/bookings/me")) {
        return new Response(
          JSON.stringify([
            {
              id: 5,
              event_id: 10,
              tickets: 4,
              cancelled_tickets: 1,
              remaining_tickets: 3,
              unit_ticket_price: "699.00",
              total_price: "2097.00",
              booked_at: new Date().toISOString(),
              status: "confirmed",
              event_name: "Comedy Night",
              event_date_time: futureDate,
            },
          ]),
          { status: 200 }
        );
      }
      return new Response("{}", { status: 404 });
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Comedy Night")).toBeInTheDocument();
    });

    const categorySelect = screen.getByLabelText("Filter by category");
    expect(categorySelect).toHaveTextContent("Standup");

    fireEvent.click(screen.getByRole("button", { name: /My bookings/i }));
    await waitFor(() => {
      expect(screen.getByText(/Partially cancelled/i)).toBeInTheDocument();
      expect(screen.getByText(/3 of 4 ticket\(s\) remaining/i)).toBeInTheDocument();
    });
  });
});

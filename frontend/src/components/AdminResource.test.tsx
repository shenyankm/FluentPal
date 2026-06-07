// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AdminResource } from "@/components/AdminResource";
import { I18nProvider } from "@/i18n/provider";
import { apiFetch } from "@/lib/api";

vi.mock("@/lib/api", () => ({
  apiFetch: vi.fn(),
}));

const mockApiFetch = vi.mocked(apiFetch);
const endpoint = "/api/v1/admin/scenarios";

const rows = [
  {
    id: "scenario-1",
    title: "Behavioral Interview",
    status: "active",
    created_at: "2026-06-01T00:00:00Z",
  },
  {
    id: "scenario-2",
    title: "Ordering Coffee",
    is_active: false,
    created_at: "2026-06-02T00:00:00Z",
  },
];

function renderResource(props?: Partial<Parameters<typeof AdminResource>[0]>) {
  return render(
    <I18nProvider>
      <AdminResource titleKey="admin.scenarios.title" endpoint={endpoint} {...props} />
    </I18nProvider>,
  );
}

describe("AdminResource", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it("loads and renders admin resource rows with status text", async () => {
    mockApiFetch.mockResolvedValueOnce(rows);

    renderResource();

    expect(await screen.findByText("Behavioral Interview")).toBeTruthy();
    expect(screen.getByText("Ordering Coffee")).toBeTruthy();
    expect(
      screen.getByText(
        "Review current records and edit JSON payloads without changing backend contracts.",
      ),
    ).toBeTruthy();
    expect(screen.getByText("active")).toBeTruthy();
    expect(screen.getByText("false")).toBeTruthy();
    expect(mockApiFetch).toHaveBeenCalledWith(endpoint);
  });

  it("surfaces load failures from the admin resource request", async () => {
    mockApiFetch.mockRejectedValueOnce(new Error("admin API unavailable"));

    renderResource();

    expect(await screen.findByText("Request failed")).toBeTruthy();
    expect(screen.getByText("admin API unavailable")).toBeTruthy();
  });

  it("falls back to translated load failure copy for non-Error failures", async () => {
    mockApiFetch.mockRejectedValueOnce("network down");

    renderResource();

    expect(await screen.findByText("Failed to load")).toBeTruthy();
  });

  it("creates a new resource and reloads the list", async () => {
    mockApiFetch
      .mockResolvedValueOnce(rows)
      .mockResolvedValueOnce({ id: "scenario-3" })
      .mockResolvedValueOnce([...rows, { id: "scenario-3", title: "Airport Check-in" }]);

    renderResource();

    await screen.findByText("Behavioral Interview");
    fireEvent.change(screen.getByLabelText("Create new item"), {
      target: {
        value: JSON.stringify({
          slug: "airport-check-in",
          title: "Airport Check-in",
          is_active: true,
        }),
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create" }));

    await waitFor(() => expect(mockApiFetch).toHaveBeenCalledTimes(3));
    expect(mockApiFetch).toHaveBeenNthCalledWith(2, endpoint, {
      method: "POST",
      body: JSON.stringify({
        slug: "airport-check-in",
        title: "Airport Check-in",
        is_active: true,
      }),
    });
    expect(mockApiFetch).toHaveBeenNthCalledWith(3, endpoint);
    expect(await screen.findByText("Airport Check-in")).toBeTruthy();
  });

  it("edits a selected resource and sends a PATCH request", async () => {
    mockApiFetch
      .mockResolvedValueOnce(rows)
      .mockResolvedValueOnce({ id: "scenario-1" })
      .mockResolvedValueOnce([{ ...rows[0], title: "Updated Interview" }, rows[1]]);

    renderResource();

    const firstRow = (await screen.findByText("Behavioral Interview")).closest("tr");
    expect(firstRow).toBeTruthy();
    fireEvent.click(within(firstRow as HTMLTableRowElement).getByRole("button", { name: "Edit" }));
    expect(screen.getByText("Editing scenario-1")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("Editing scenario-1"), {
      target: { value: JSON.stringify({ title: "Updated Interview", is_active: true }) },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));

    await waitFor(() => expect(mockApiFetch).toHaveBeenCalledTimes(3));
    expect(mockApiFetch).toHaveBeenNthCalledWith(2, `${endpoint}/scenario-1`, {
      method: "PATCH",
      body: JSON.stringify({ title: "Updated Interview", is_active: true }),
    });
    expect(await screen.findByText("Updated Interview")).toBeTruthy();
  });

  it("deletes a selected resource and reloads the list", async () => {
    mockApiFetch
      .mockResolvedValueOnce(rows)
      .mockResolvedValueOnce({ ok: true })
      .mockResolvedValueOnce([rows[1]]);

    renderResource();

    const firstRow = (await screen.findByText("Behavioral Interview")).closest("tr");
    expect(firstRow).toBeTruthy();
    fireEvent.click(
      within(firstRow as HTMLTableRowElement).getByRole("button", { name: "Delete" }),
    );

    await waitFor(() => expect(mockApiFetch).toHaveBeenCalledTimes(3));
    expect(mockApiFetch).toHaveBeenNthCalledWith(2, `${endpoint}/scenario-1`, {
      method: "DELETE",
    });
    expect(mockApiFetch).toHaveBeenNthCalledWith(3, endpoint);
  });

  it("shows translated invalid request copy for invalid JSON without sending a write request", async () => {
    mockApiFetch.mockResolvedValueOnce(rows);

    renderResource();

    await screen.findByText("Behavioral Interview");
    fireEvent.change(screen.getByLabelText("Create new item"), { target: { value: "{" } });
    fireEvent.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByText("Invalid JSON or request failed")).toBeTruthy();
    expect(mockApiFetch).toHaveBeenCalledTimes(1);
  });

  it("shows request failure copy when a write operation fails", async () => {
    mockApiFetch
      .mockResolvedValueOnce(rows)
      .mockRejectedValueOnce(new Error("database write failed"));

    renderResource();

    await screen.findByText("Behavioral Interview");
    fireEvent.change(screen.getByLabelText("Create new item"), {
      target: { value: JSON.stringify({ title: "Broken Scenario" }) },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByText("Request failed")).toBeTruthy();
    expect(screen.getByText("database write failed")).toBeTruthy();
  });

  it("renders read-only resources without create, edit, or delete controls", async () => {
    mockApiFetch.mockResolvedValueOnce(rows[0]);

    renderResource({
      titleKey: "admin.users.title",
      endpoint: "/api/v1/admin/users",
      writable: false,
    });

    expect(await screen.findByText("Behavioral Interview")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "New" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Create" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Delete" })).toBeNull();
    expect(mockApiFetch).toHaveBeenCalledWith("/api/v1/admin/users");
  });
});

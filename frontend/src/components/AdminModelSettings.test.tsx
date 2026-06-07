// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AdminModelSettings } from "@/components/AdminModelSettings";
import { apiFetch } from "@/lib/api";

vi.mock("@/lib/api", () => ({
  apiFetch: vi.fn(),
}));

const mockApiFetch = vi.mocked(apiFetch);

const settings = [
  {
    id: "setting-1",
    capability: "report",
    provider: "dashscope",
    model_name: "qwen-turbo",
    enabled: true,
  },
  {
    id: "setting-2",
    capability: "correction",
    provider: "dashscope",
    model_name: "qwen-plus",
    enabled: false,
  },
];

describe("AdminModelSettings", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it("shows loading feedback during the initial request", () => {
    mockApiFetch.mockImplementationOnce(() => new Promise(() => {}));

    render(<AdminModelSettings />);

    expect(screen.getByText("Loading model settings...")).toBeTruthy();
  });

  it("renders model settings without generic CRUD actions", async () => {
    mockApiFetch.mockResolvedValueOnce(settings);

    render(<AdminModelSettings />);

    expect(await screen.findByText("report")).toBeTruthy();
    expect(screen.getAllByText("dashscope")).toHaveLength(2);
    expect(screen.getByDisplayValue("qwen-turbo")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /new/i })).toBeNull();
    expect(screen.queryByRole("button", { name: /create/i })).toBeNull();
    expect(screen.queryByRole("button", { name: /delete/i })).toBeNull();
  });

  it("updates a model setting through query params without a request body", async () => {
    mockApiFetch
      .mockResolvedValueOnce(settings)
      .mockResolvedValueOnce({ capability: "report", model_name: "qwen-plus" })
      .mockResolvedValueOnce([{ ...settings[0], model_name: "qwen-plus" }, settings[1]]);

    render(<AdminModelSettings />);

    const modelInput = await screen.findByLabelText("Model name for report");
    fireEvent.change(modelInput, { target: { value: " qwen-plus " } });
    fireEvent.click(screen.getByRole("button", { name: "Save model for report" }));

    await waitFor(() => expect(mockApiFetch).toHaveBeenCalledTimes(3));
    expect(mockApiFetch).toHaveBeenNthCalledWith(
      2,
      "/api/v1/admin/settings?capability=report&model_name=qwen-plus",
      {
        method: "PATCH",
      },
    );
    expect((mockApiFetch.mock.calls[1][1] as RequestInit).body).toBeUndefined();
    expect(mockApiFetch.mock.calls[2][0]).toBe("/api/v1/admin/settings");
  });

  it("does not send an update when the model name is empty", async () => {
    mockApiFetch.mockResolvedValueOnce(settings);

    render(<AdminModelSettings />);

    const modelInput = await screen.findByLabelText("Model name for report");
    fireEvent.change(modelInput, { target: { value: "   " } });
    expect(
      (screen.getByRole("button", { name: "Save model for report" }) as HTMLButtonElement).disabled,
    ).toBe(true);
    expect(mockApiFetch).toHaveBeenCalledTimes(1);
  });

  it("surfaces a destructive alert when the initial request fails", async () => {
    mockApiFetch.mockRejectedValueOnce(new Error("403 forbidden"));

    render(<AdminModelSettings />);

    expect(await screen.findByText("Request failed")).toBeTruthy();
    expect(screen.getByText("403 forbidden")).toBeTruthy();
  });

  it("falls back to a translated load error for non-Error failures", async () => {
    mockApiFetch.mockRejectedValueOnce("boom");

    render(<AdminModelSettings />);

    expect(await screen.findByText("Failed to load model settings")).toBeTruthy();
  });

  it("renders an empty state when no model settings exist", async () => {
    mockApiFetch.mockResolvedValueOnce([]);

    render(<AdminModelSettings />);

    expect(await screen.findByText("No model settings found.")).toBeTruthy();
  });

  it("shows an update error when saving a model setting fails", async () => {
    mockApiFetch
      .mockResolvedValueOnce(settings)
      .mockRejectedValueOnce(new Error("upstream timeout"));

    render(<AdminModelSettings />);

    const modelInput = await screen.findByLabelText("Model name for report");
    fireEvent.change(modelInput, { target: { value: "qwen-max" } });
    fireEvent.click(screen.getByRole("button", { name: "Save model for report" }));

    expect(await screen.findByText("upstream timeout")).toBeTruthy();
    expect(screen.getByText("Request failed")).toBeTruthy();
  });
});

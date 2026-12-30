import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";
import App from "./App.jsx";

afterEach(() => vi.unstubAllGlobals());

function renderAt(path) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

test("보안관리 화면에 API 연결 결과를 보여준다", async () => {
  const fetchMock = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({ service: "security-api", database: "security_db" }),
  });
  vi.stubGlobal("fetch", fetchMock);
  renderAt("/admin");
  expect(await screen.findByText("연결 성공: security-api / security_db")).toBeTruthy();
  expect(fetchMock).toHaveBeenCalledWith("/api/admin/status");
});

test("API가 실패하면 실패 메시지를 보여준다", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 502 }));
  renderAt("/target");
  expect(await screen.findByText("연결 실패: HTTP 502")).toBeTruthy();
});

const base = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");
export class ApiError extends Error {
  constructor(
    public status: number,
    public details: unknown,
  ) {
    super(`API request failed (${status})`);
    this.name = "ApiError";
  }
}
function csrfCookie() {
  return document.cookie
    .split(";")
    .map((s) => s.trim())
    .find((s) => s.startsWith("csrftoken="))
    ?.slice(10);
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  if (!path.startsWith("/") || path.startsWith("//"))
    throw new Error("Expected relative API path");
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  const method = (options.method || "GET").toUpperCase();
  if (options.body && typeof options.body === "string")
    headers.set("Content-Type", "application/json");
  if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
    const token = csrfCookie();
    if (!token) throw new Error("Missing CSRF cookie");
    headers.set("X-CSRFToken", decodeURIComponent(token));
  }
  const response = await fetch(base + path, {
    ...options,
    headers,
    credentials: "include",
  });
  const raw = await response.text();
  let data: unknown = raw;
  try {
    data = raw ? JSON.parse(raw) : undefined;
  } catch {
    /* non-JSON error */
  }
  if (!response.ok) throw new ApiError(response.status, data);
  return data as T;
}

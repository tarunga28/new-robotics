/**
 * Central typed API client for VISION-X FastAPI backend (Part 14).
 * Never fabricates data; surfaces actual HTTP, timeout, and network errors.
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  readonly status: number | null;
  readonly detail: string;

  constructor(message: string, status: number | null = null, detail = "") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail || message;
  }
}

async function requestJson<T>(
  path: string,
  options: RequestInit & { timeoutMs?: number } = {}
): Promise<T> {
  const { timeoutMs = 5000, ...init } = options;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init.headers ?? {}),
      },
      signal: controller.signal,
      cache: "no-store",
    });

    const text = await res.text();
    let parsed: unknown = null;
    if (text) {
      try {
        parsed = JSON.parse(text);
      } catch {
        throw new ApiError(`Invalid JSON response from ${path}`, res.status, text);
      }
    }

    if (!res.ok) {
      const detail =
        typeof parsed === "object" && parsed !== null && "detail" in parsed
          ? String((parsed as { detail: unknown }).detail)
          : res.statusText;
      throw new ApiError(`HTTP ${res.status}: ${detail}`, res.status, detail);
    }
    return parsed as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof Error && err.name === "AbortError") {
      throw new ApiError(`Request to ${path} timed out after ${timeoutMs}ms`, null, "timeout");
    }
    throw new ApiError(
      `Backend unavailable (${err instanceof Error ? err.message : "network error"})`,
      null,
      "network_error"
    );
  } finally {
    clearTimeout(timer);
  }
}

export function apiGet<T>(path: string, timeoutMs = 5000): Promise<T> {
  return requestJson<T>(path, { method: "GET", timeoutMs });
}

export function apiPost<T>(path: string, body?: unknown, timeoutMs = 8000): Promise<T> {
  return requestJson<T>(path, {
    method: "POST",
    body: body !== undefined ? JSON.stringify(body) : undefined,
    timeoutMs,
  });
}

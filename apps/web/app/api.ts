export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const form = body instanceof FormData;
  const response = await fetch("/api/v1" + path, {
    method,
    headers: body && !form ? { "Content-Type": "application/json" } : undefined,
    body: body === undefined ? undefined : form ? body : JSON.stringify(body),
    cache: "no-store",
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    const detail = error?.detail;
    throw new ApiError(response.status, typeof detail === "string" ? detail :
      Array.isArray(detail) ? detail.map((item: { msg: string }) => item.msg).join(". ") : "The atelier service could not complete your request.");
  }
  return response.json();
}

export class ApiError extends Error {
  constructor(readonly status: number, message: string) { super(message); }
}

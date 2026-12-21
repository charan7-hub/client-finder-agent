export const base = import.meta.env.VITE_API_URL || "/api";
export async function api(path: string, method = "GET", data?: unknown) {
  const response = await fetch(base + path, {method, headers: {"Content-Type":"application/json"}, body: data === undefined ? undefined : JSON.stringify(data)});
  if (!response.ok) {
    let detail = "";
    try {
      const payload = await response.json();
      if (typeof payload.detail === "string") detail = ": " + payload.detail;
    } catch { /* The server may return a non-JSON error. */ }
    throw new Error("Request failed (" + response.status + ")" + detail);
  }
  return response.json();
}


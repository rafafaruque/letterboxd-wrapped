import { APIError } from "./errors";

export async function requestJSON(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 20000);
  try {
    const response = await fetch(path, {
      ...options,
      signal: controller.signal,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new APIError(data.error);
    return data;
  } catch (error) {
    if (error.name === "AbortError")
      throw new Error("The connection timed out. Please try again.");
    if (error instanceof TypeError)
      throw new Error(
        "Could not connect to the server. Check your connection and try again.",
      );
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

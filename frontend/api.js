export class ApiError extends Error {
  constructor(message, status = 0, payload = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

async function readResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return response.json();
  }
  return response.text();
}

export const API_TIMEOUT_MS = 30000;
export const TROUBLESHOOT_TIMEOUT_MS = 60000;
export const UPLOAD_TIMEOUT_MS = 150000;

export async function apiRequest(path, options = {}) {
  const { timeoutMs = API_TIMEOUT_MS, ...fetchOptions } = options;
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(path, {
      credentials: "same-origin",
      redirect: "follow",
      signal: controller.signal,
      ...fetchOptions,
      headers: {
        Accept: "application/json, text/html;q=0.9",
        "X-Requested-With": "XMLHttpRequest",
        ...(fetchOptions.headers || {}),
      },
    });

    const payload = await readResponse(response);
    if (!response.ok) {
      const message = typeof payload === "object" && payload?.error
        ? payload.error
        : response.status === 401
          ? "Please log in again."
          : response.status === 403
            ? "You do not have permission to continue."
            : response.status === 413
              ? "The submitted file or content is too large."
              : "The request could not be completed.";
      throw new ApiError(message, response.status, payload);
    }
    return { response, payload };
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error.name === "AbortError") {
      throw new ApiError("The request timed out. Please try again.", 0);
    }
    throw new ApiError("Unable to reach alalAI. Check your connection and try again.", 0);
  } finally {
    window.clearTimeout(timeout);
  }
}

export function postForm(path, form, files = []) {
  const formData = new FormData(form);
  files.forEach((file) => formData.append("attachments", file, file.name));
  const hasFiles = files.length > 0
    || Array.from(formData.values()).some((value) => typeof value !== "string");
  if (hasFiles) {
    return apiRequest(path, { method: "POST", body: formData, timeoutMs: UPLOAD_TIMEOUT_MS });
  }
  return apiRequest(path, {
    method: "POST",
    body: new URLSearchParams(formData),
    timeoutMs: TROUBLESHOOT_TIMEOUT_MS,
  });
}

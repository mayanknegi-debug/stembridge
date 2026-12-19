import type {
  ApiStatusResponse,
  DocumentJobDetail,
  DocumentJobSummary,
  RuntimeSettings,
  RuntimeSettingsUpdate,
} from "../types";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  listDocuments: () => requestJson<DocumentJobSummary[]>("/api/documents"),
  getDocument: (jobId: string) => requestJson<DocumentJobDetail>(`/api/documents/${jobId}`),
  uploadPdf: async (file: File, documentTitle: string, permissionConfirmed: boolean) => {
    const form = new FormData();
    form.append("file", file);
    form.append("document_title", documentTitle);
    form.append("permission_confirmed", String(permissionConfirmed));
    return requestJson<DocumentJobSummary>("/api/documents/upload", {
      method: "POST",
      body: form,
    });
  },
  resumeDocument: (jobId: string) =>
    requestJson<DocumentJobSummary>(`/api/documents/${jobId}/resume`, { method: "POST" }),
  deleteDocument: (jobId: string) =>
    requestJson<void>(`/api/documents/${jobId}`, { method: "DELETE" }),
  getApiStatus: () => requestJson<ApiStatusResponse>("/api/status"),
  getSettings: () => requestJson<RuntimeSettings>("/api/settings"),
  updateSettings: (payload: RuntimeSettingsUpdate) =>
    requestJson<RuntimeSettings>("/api/settings", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};

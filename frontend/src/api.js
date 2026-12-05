async function req(path, opts = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (!res.ok) {
    const t = await res.text();
    let detail = t;
    try {
      const data = JSON.parse(t);
      if (data && typeof data.detail === "string") detail = data.detail;
      else if (data && data.detail) detail = JSON.stringify(data.detail);
    } catch {
      /* 非 JSON 错误体，沿用原文 */
    }
    throw new Error(detail || res.statusText);
  }
  return res.json();
}

export const api = {
  get: (p) => req(p),
  post: (p, body) => req(p, { method: "POST", body: JSON.stringify(body ?? {}) }),
};

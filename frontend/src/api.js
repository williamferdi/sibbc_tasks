// Thin client for Frappe whitelisted methods. Uses the logged-in session cookie.

const P = "sibbc_tasks.api.";

function stripHtml(s) {
	const div = document.createElement("div");
	div.innerHTML = s;
	return div.textContent || div.innerText || s;
}

function extractError(data, status) {
	try {
		if (data._server_messages) {
			const msgs = JSON.parse(data._server_messages).map((m) => {
				try {
					return JSON.parse(m).message;
				} catch {
					return m;
				}
			});
			if (msgs.length) return stripHtml(msgs.join("\n"));
		}
	} catch {
		/* ignore */
	}
	if (data.exception) return stripHtml(String(data.exception).split(":").slice(1).join(":").trim() || data.exception);
	if (status === 403) return "You are not permitted to do this.";
	return "Something went wrong. Please try again.";
}

export async function call(method, args = {}) {
	const full = /^(sibbc_tasks|frappe)\./.test(method) ? method : P + method;
	const url = "/api/method/" + full;
	const res = await fetch(url, {
		method: "POST",
		credentials: "same-origin",
		headers: {
			Accept: "application/json",
			"Content-Type": "application/json",
			"X-Frappe-CSRF-Token": window.csrf_token || "",
		},
		body: JSON.stringify(args),
	});
	let data = {};
	try {
		data = await res.json();
	} catch {
		/* non-json */
	}
	if (!res.ok) {
		if (data.exc_type === "SessionExpired" || (res.status === 403 && data.session_expired)) {
			window.location.href = "/login?redirect-to=" + encodeURIComponent(location.pathname);
		}
		const err = new Error(extractError(data, res.status));
		err.status = res.status;
		err.excType = data.exc_type;
		throw err;
	}
	return data.message;
}

export async function uploadFile(file, doctype, docname) {
	const form = new FormData();
	form.append("file", file, file.name);
	form.append("is_private", "1");
	form.append("doctype", doctype);
	form.append("docname", docname);
	const res = await fetch("/api/method/upload_file", {
		method: "POST",
		credentials: "same-origin",
		headers: { Accept: "application/json", "X-Frappe-CSRF-Token": window.csrf_token || "" },
		body: form,
	});
	const data = await res.json().catch(() => ({}));
	if (!res.ok) throw new Error(extractError(data, res.status));
	return data.message;
}

export function logout() {
	return fetch("/api/method/logout", { method: "POST", credentials: "same-origin" }).finally(() => {
		window.location.href = "/login";
	});
}

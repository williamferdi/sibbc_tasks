export const STATUS_STYLE = {
	Open: "bg-slate-100 text-slate-700",
	"In Progress": "bg-blue-100 text-blue-700",
	"Submitted for Review": "bg-amber-100 text-amber-800",
	"Changes Requested": "bg-orange-100 text-orange-800",
	Completed: "bg-emerald-100 text-emerald-700",
	Cancelled: "bg-slate-100 text-slate-400 line-through",
};

export const STATUS_LABEL = {
	"Submitted for Review": "In Review",
	"Changes Requested": "Needs Changes",
};

export const STATUS_ACTION = {
	"In Progress": "Start",
	"Submitted for Review": "Submit for review",
	Completed: "Mark complete",
	Open: "Reopen",
	Cancelled: "Cancel task",
};

export const PRIORITY_STYLE = {
	Urgent: "bg-red-100 text-red-700",
	High: "bg-orange-100 text-orange-700",
	Medium: "bg-sky-100 text-sky-700",
	Low: "bg-slate-100 text-slate-600",
};

export const BOARD_COLUMNS = ["Open", "In Progress", "Changes Requested", "Submitted for Review", "Completed"];

function toDate(d) {
	if (!d) return null;
	const [y, m, day] = String(d).slice(0, 10).split("-").map(Number);
	return new Date(y, m - 1, day);
}

function today() {
	const t = new Date();
	return new Date(t.getFullYear(), t.getMonth(), t.getDate());
}

export function isoDate(d = new Date()) {
	const p = (n) => String(n).padStart(2, "0");
	return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function addDays(d, n) {
	const x = new Date(d);
	x.setDate(x.getDate() + n);
	return x;
}

export function formatDate(d) {
	const dt = toDate(d);
	if (!dt) return "";
	return dt.toLocaleDateString(undefined, { day: "numeric", month: "short", year: dt.getFullYear() !== new Date().getFullYear() ? "numeric" : undefined });
}

export function formatDateTime(d) {
	if (!d) return "";
	const dt = new Date(String(d).replace(" ", "T"));
	return dt.toLocaleString(undefined, { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

export function dueLabel(task) {
	if (!task.due_date) return { text: "No due date", cls: "text-slate-400" };
	const diff = Math.round((toDate(task.due_date) - today()) / 86400000);
	const closed = ["Completed", "Cancelled"].includes(task.status);
	if (closed) return { text: formatDate(task.due_date), cls: "text-slate-500" };
	if (diff < 0) return { text: `${-diff}d overdue`, cls: "text-red-600 font-semibold" };
	if (diff === 0) return { text: "Due today", cls: "text-amber-600 font-semibold" };
	if (diff === 1) return { text: "Due tomorrow", cls: "text-amber-600" };
	if (diff < 7) return { text: `Due in ${diff} days`, cls: "text-slate-600" };
	return { text: formatDate(task.due_date), cls: "text-slate-500" };
}

export function initials(name) {
	return (name || "?")
		.split(/[\s@.]+/)
		.filter(Boolean)
		.slice(0, 2)
		.map((s) => s[0].toUpperCase())
		.join("");
}

export function statusLabel(s) {
	return STATUS_LABEL[s] || s;
}

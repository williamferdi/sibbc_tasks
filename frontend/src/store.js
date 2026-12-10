import { reactive } from "vue";
import { call } from "./api";

export const store = reactive({
	ready: false,
	boot: null,
	counts: {},
	toasts: [],
	dept: null, // currently selected manageable department
});

let toastId = 0;
export function toast(message, type = "success") {
	const id = ++toastId;
	store.toasts.push({ id, message, type });
	setTimeout(() => {
		const i = store.toasts.findIndex((t) => t.id === id);
		if (i > -1) store.toasts.splice(i, 1);
	}, type === "error" ? 6000 : 3000);
}

export function toastError(e) {
	toast(e?.message || String(e), "error");
}

export async function loadBoot() {
	store.boot = await call("session.get_boot");
	const managed = manageableDepts();
	let saved = null;
	try {
		saved = localStorage.getItem("tm_dept");
	} catch {
		/* storage blocked */
	}
	store.dept = managed.find((d) => d.name === saved)?.name || managed[0]?.name || null;
	store.ready = true;
	refreshCounts();
}

export async function refreshCounts() {
	try {
		store.counts = await call("tasks.get_my_counts");
	} catch {
		/* ignore */
	}
}

export function setDept(name) {
	store.dept = name;
	try {
		localStorage.setItem("tm_dept", name);
	} catch {
		/* storage blocked */
	}
}

export function manageableDepts() {
	return (store.boot?.departments || []).filter((d) => d.can_manage);
}

export function memberDepts() {
	return (store.boot?.departments || []).filter((d) => d.is_member || d.can_manage);
}

export function deptColor(name) {
	return store.boot?.departments?.find((d) => d.name === name)?.color || "#64748b";
}

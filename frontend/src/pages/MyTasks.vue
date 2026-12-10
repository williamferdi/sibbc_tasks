<template>
	<div class="mx-auto max-w-5xl px-4 py-5 sm:px-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-bold text-slate-900">Hello, {{ firstName }} 👋</h1>
				<p class="text-sm text-slate-500">{{ summary }}</p>
			</div>
			<div class="flex items-center gap-2">
				<div class="hidden rounded-lg border border-slate-200 bg-white p-0.5 sm:flex">
					<button :class="['rounded-md p-1.5', layout === 'list' ? 'bg-slate-100 text-slate-900' : 'text-slate-400']" title="List" @click="setLayout('list')"><Icon name="list" cls="h-4 w-4" /></button>
					<button :class="['rounded-md p-1.5', layout === 'board' ? 'bg-slate-100 text-slate-900' : 'text-slate-400']" title="Board" @click="setLayout('board')"><Icon name="board" cls="h-4 w-4" /></button>
				</div>
				<button v-if="canCreate" class="btn-primary" @click="formOpen = true"><Icon name="plus" cls="h-4 w-4" />New task</button>
			</div>
		</div>

		<div class="-mx-4 mt-4 flex gap-1 overflow-x-auto px-4 pb-1 sm:mx-0 sm:px-0">
			<button v-for="t in tabs" :key="t.key" :class="['tab', view === t.key && 'tab-active']" @click="view = t.key">
				{{ t.label }}<span v-if="t.count" :class="['ml-1.5 rounded-full px-1.5 text-xs', view === t.key ? 'bg-white/25' : t.tone || 'bg-slate-200']">{{ t.count }}</span>
			</button>
		</div>

		<Spinner v-if="loading && !tasks.length" />
		<Empty v-else-if="!tasks.length" :title="emptyTitle" text="Tasks assigned to you will show up here." icon="check-square" />

		<div v-else-if="layout === 'board' && !['done', 'review'].includes(view)" class="-mx-4 mt-4 flex gap-3 overflow-x-auto px-4 pb-4 sm:mx-0 sm:px-0">
			<div v-for="col in boardCols" :key="col.status" class="w-72 shrink-0">
				<div class="mb-2 flex items-center gap-2 px-1 text-sm font-semibold text-slate-600">
					<StatusBadge :status="col.status" /><span class="text-slate-400">{{ col.tasks.length }}</span>
				</div>
				<div class="space-y-2">
					<TaskCard v-for="t in col.tasks" :key="t.name" :task="t" :show-status="false" show-dept />
				</div>
			</div>
		</div>

		<div v-else class="mt-4 space-y-6">
			<section v-for="g in groups" :key="g.label">
				<h2 v-if="g.label" :class="['mb-2 text-xs font-semibold uppercase tracking-wide', g.tone || 'text-slate-500']">{{ g.label }} · {{ g.tasks.length }}</h2>
				<div class="grid gap-2 sm:grid-cols-2">
					<TaskCard v-for="t in g.tasks" :key="t.name" :task="t" :show-dept="multiDept" :show-assignee="view === 'created'" />
				</div>
			</section>
		</div>

		<TaskForm :open="formOpen" @close="formOpen = false" @saved="onCreated" />
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { call } from "../api";
import { memberDepts, refreshCounts, store, toastError } from "../store";
import { addDays, BOARD_COLUMNS, isoDate } from "../utils";
import Icon from "../components/Icon.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";
import TaskCard from "../components/TaskCard.vue";
import TaskForm from "../components/TaskForm.vue";
import StatusBadge from "../components/StatusBadge.vue";

const router = useRouter();
const tasks = ref([]);
const loading = ref(false);
const formOpen = ref(false);
const view = ref(sessionGet("tm_my_view") || "active");
const layout = ref(sessionGet("tm_my_layout") || "list");

function sessionGet(k) {
	try {
		return localStorage.getItem(k);
	} catch {
		return null;
	}
}
function setLayout(l) {
	layout.value = l;
	try {
		localStorage.setItem("tm_my_layout", l);
	} catch {
		/* ignore */
	}
}

const firstName = computed(() => (store.boot.full_name || "").split(" ")[0]);
const multiDept = computed(() => memberDepts().length > 1);
const canCreate = computed(() => store.boot.settings.allow_member_task_creation || memberDepts().some((d) => d.can_manage));

const c = computed(() => store.counts || {});
const summary = computed(() => {
	const parts = [];
	if (c.value.overdue) parts.push(`${c.value.overdue} overdue`);
	if (c.value.today) parts.push(`${c.value.today} due today or earlier`);
	parts.push(`${c.value.active || 0} open in total`);
	return parts.join(" · ");
});

const tabs = computed(() => [
	{ key: "active", label: "Open", count: c.value.active },
	{ key: "today", label: "Due today", count: c.value.today, tone: "bg-amber-100 text-amber-800" },
	{ key: "overdue", label: "Overdue", count: c.value.overdue, tone: "bg-red-100 text-red-700" },
	{ key: "week", label: "Next 7 days" },
	{ key: "review", label: "In review", count: c.value.review },
	{ key: "done", label: "Completed" },
	{ key: "created", label: "Assigned by me" },
]);

const emptyTitle = computed(() => ({
	overdue: "Nothing overdue — great job!",
	today: "Nothing due today",
	review: "Nothing waiting for review",
	done: "No completed tasks yet",
	created: "You haven't assigned tasks to others",
})[view.value] || "You're all caught up");

const groups = computed(() => {
	if (view.value !== "active") return [{ label: "", tasks: tasks.value }];
	const today = isoDate();
	const week = isoDate(addDays(new Date(), 7));
	const g = { overdue: [], today: [], week: [], later: [], none: [] };
	for (const t of tasks.value) {
		if (!t.due_date) g.none.push(t);
		else if (t.due_date < today) g.overdue.push(t);
		else if (t.due_date === today) g.today.push(t);
		else if (t.due_date <= week) g.week.push(t);
		else g.later.push(t);
	}
	return [
		{ label: "Overdue", tasks: g.overdue, tone: "text-red-600" },
		{ label: "Today", tasks: g.today, tone: "text-amber-600" },
		{ label: "Next 7 days", tasks: g.week },
		{ label: "Later", tasks: g.later },
		{ label: "No due date", tasks: g.none },
	].filter((x) => x.tasks.length);
});

const boardCols = computed(() =>
	BOARD_COLUMNS.filter((s) => s !== "Completed").map((status) => ({ status, tasks: tasks.value.filter((t) => t.status === status) }))
);

async function load() {
	loading.value = true;
	try {
		tasks.value = await call("tasks.get_my_tasks", { view: view.value });
	} catch (e) {
		toastError(e);
	} finally {
		loading.value = false;
	}
}

watch(view, (v) => {
	try {
		localStorage.setItem("tm_my_view", v);
	} catch {
		/* ignore */
	}
	tasks.value = [];
	load();
});

function onCreated(name) {
	refreshCounts();
	router.push({ name: "task", params: { name } });
}

onMounted(() => {
	load();
	refreshCounts();
});
</script>

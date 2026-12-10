<template>
	<div class="px-4 py-5 sm:px-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div class="flex flex-wrap items-center gap-3">
				<h1 class="text-xl font-bold text-slate-900">Board</h1>
				<DeptPicker :model-value="dept" @update:model-value="changeDept" />
			</div>
			<button class="btn-primary" @click="formOpen = true"><Icon name="plus" cls="h-4 w-4" />New task</button>
		</div>

		<div class="mt-4 flex flex-wrap items-center gap-2">
			<div class="relative w-full sm:w-60">
				<Icon name="search" cls="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
				<input v-model="search" class="input pl-8" placeholder="Search tasks…" />
			</div>
			<select v-model="assignee" class="input w-auto">
				<option value="">Everyone</option>
				<option v-for="u in users" :key="u.value" :value="u.value">{{ u.label }}</option>
			</select>
			<select v-model="priority" class="input w-auto">
				<option value="">Any priority</option>
				<option v-for="p in ['Urgent', 'High', 'Medium', 'Low']" :key="p">{{ p }}</option>
			</select>
			<label class="flex items-center gap-1.5 text-sm text-slate-600"><input v-model="overdueOnly" type="checkbox" class="h-4 w-4 rounded" />Overdue only</label>
			<button class="btn-ghost" title="Refresh" @click="load"><Icon name="refresh" cls="h-4 w-4" /></button>
		</div>

		<Empty v-if="!dept" title="No department" text="You are not the head of any department." icon="building" />
		<Spinner v-else-if="loading && !tasks.length" />
		<div v-else class="-mx-4 mt-4 flex gap-3 overflow-x-auto px-4 pb-6 sm:mx-0 sm:px-0">
			<div
				v-for="col in columns"
				:key="col.status"
				:class="['flex w-72 shrink-0 flex-col rounded-xl bg-slate-100/70 p-2 transition', dragOver === col.status && 'ring-2 ring-blue-400']"
				@dragover.prevent="dragOver = col.status"
				@dragleave="dragOver = null"
				@drop.prevent="drop(col.status)"
			>
				<div class="mb-2 flex items-center justify-between px-1">
					<StatusBadge :status="col.status" />
					<span class="text-xs font-semibold text-slate-500">{{ col.tasks.length }}</span>
				</div>
				<p v-if="col.status === 'Completed'" class="-mt-1 mb-2 px-1 text-[11px] text-slate-400">Last 30 days</p>
				<div class="min-h-[4rem] space-y-2">
					<div v-for="t in col.tasks" :key="t.name" draggable="true" @dragstart="dragging = t" @dragend="dragging = null">
						<TaskCard :task="t" :show-status="false" show-assignee />
					</div>
				</div>
			</div>
		</div>

		<TaskForm :open="formOpen" :department="dept" :assignee="assignee" @close="formOpen = false" @saved="load" />
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { call } from "../api";
import { manageableDepts, refreshCounts, setDept, store, toast, toastError } from "../store";
import { BOARD_COLUMNS, isoDate } from "../utils";
import Icon from "../components/Icon.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";
import TaskCard from "../components/TaskCard.vue";
import TaskForm from "../components/TaskForm.vue";
import StatusBadge from "../components/StatusBadge.vue";
import DeptPicker from "../components/DeptPicker.vue";

const route = useRoute();
const router = useRouter();
const dept = ref(route.params.dept || store.dept || manageableDepts()[0]?.name);
const tasks = ref([]);
const users = ref([]);
const loading = ref(false);
const formOpen = ref(false);
const search = ref("");
const assignee = ref("");
const priority = ref("");
const overdueOnly = ref(false);
const dragging = ref(null);
const dragOver = ref(null);

const filtered = computed(() => {
	const q = search.value.trim().toLowerCase();
	const today = isoDate();
	return tasks.value.filter(
		(t) =>
			(!q || t.title.toLowerCase().includes(q) || (t.assigned_to_name || "").toLowerCase().includes(q)) &&
			(!assignee.value || t.assigned_to === assignee.value) &&
			(!priority.value || t.priority === priority.value) &&
			(!overdueOnly.value || (t.due_date && t.due_date < today && !["Completed", "Cancelled"].includes(t.status)))
	);
});
const columns = computed(() => BOARD_COLUMNS.map((status) => ({ status, tasks: filtered.value.filter((t) => t.status === status) })));

function changeDept(d) {
	setDept(d);
	router.replace({ name: "board", params: { dept: d } });
}

async function load() {
	if (!dept.value) return;
	loading.value = true;
	try {
		const [t, u] = await Promise.all([
			call("tasks.get_department_tasks", { department: dept.value }),
			call("tasks.get_assignable_users", { department: dept.value }),
		]);
		tasks.value = t;
		users.value = u;
	} catch (e) {
		toastError(e);
	} finally {
		loading.value = false;
	}
}

async function drop(status) {
	dragOver.value = null;
	const t = dragging.value;
	if (!t || t.status === status) return;
	if (t.status === "Submitted for Review" && ["Completed", "Changes Requested"].includes(status)) {
		router.push({ name: "task", params: { name: t.name } });
		return;
	}
	if (status === "Changes Requested") {
		toast("Use 'Request changes' on a task that is in review", "error");
		return;
	}
	const old = t.status;
	t.status = status;
	try {
		await call("tasks.set_status", { name: t.name, status });
		toast(`Moved to ${status}`);
		refreshCounts();
	} catch (e) {
		t.status = old;
		toastError(e);
	}
}

watch(dept, load);
onMounted(load);
</script>

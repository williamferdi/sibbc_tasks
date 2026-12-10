<template>
	<div class="mx-auto max-w-6xl px-4 py-5 sm:px-6">
		<!-- Admin: all departments -->
		<section v-if="store.boot.is_admin && admin" class="mb-8">
			<h1 class="text-xl font-bold text-slate-900">All departments</h1>
			<div class="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
				<StatCard label="Open tasks" :value="admin.total.open" icon="list" />
				<StatCard label="Overdue" :value="admin.total.overdue" icon="alert" :tone="admin.total.overdue ? 'text-red-600' : 'text-slate-900'" />
				<StatCard label="Done this month" :value="admin.total.done_month" icon="check" tone="text-emerald-600" />
				<StatCard label="On time (month)" :value="pct(admin.total.on_time_percent)" icon="clock" />
			</div>
			<div class="card mt-3 overflow-x-auto">
				<table class="w-full min-w-[640px] text-sm">
					<thead class="border-b border-slate-100 text-left text-xs uppercase tracking-wide text-slate-500">
						<tr><th class="p-3">Department</th><th class="p-3">Head</th><th class="p-3 text-right">Members</th><th class="p-3 text-right">Open</th><th class="p-3 text-right">Overdue</th><th class="p-3 text-right">In review</th><th class="p-3 text-right">Done (month)</th><th class="p-3 text-right">On time</th></tr>
					</thead>
					<tbody class="divide-y divide-slate-100">
						<tr v-for="d in admin.departments" :key="d.name" class="cursor-pointer hover:bg-slate-50" @click="pickDept(d.name)">
							<td class="p-3 font-medium"><span class="mr-2 inline-block h-2.5 w-2.5 rounded-full" :style="{ background: d.color || '#64748b' }"></span>{{ d.name }}</td>
							<td class="p-3 text-slate-600">{{ d.head_name }}</td>
							<td class="p-3 text-right">{{ d.members }}</td>
							<td class="p-3 text-right">{{ d.open }}</td>
							<td :class="['p-3 text-right', d.overdue && 'font-semibold text-red-600']">{{ d.overdue }}</td>
							<td class="p-3 text-right">{{ d.to_review }}</td>
							<td class="p-3 text-right text-emerald-700">{{ d.done_month }}</td>
							<td class="p-3 text-right">{{ pct(d.on_time_percent) }}</td>
						</tr>
					</tbody>
				</table>
			</div>
		</section>

		<div class="flex flex-wrap items-center gap-3">
			<h1 class="text-xl font-bold text-slate-900">Dashboard</h1>
			<DeptPicker :model-value="dept" @update:model-value="pickDept" />
		</div>

		<Spinner v-if="!data" />
		<template v-else>
			<div class="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-5">
				<StatCard label="Open" :value="data.cards.open" icon="list" :to="{ name: 'board', params: { dept } }" />
				<StatCard label="Overdue" :value="data.cards.overdue" icon="alert" :tone="data.cards.overdue ? 'text-red-600' : 'text-slate-900'" />
				<StatCard label="Due in 7 days" :value="data.cards.due_week" icon="clock" tone="text-amber-600" />
				<StatCard label="Waiting review" :value="data.cards.to_review" icon="star" to="/reviews" />
				<StatCard label="Done this month" :value="data.cards.done_month" icon="check" tone="text-emerald-600" :hint="data.cards.on_time_percent != null ? `${data.cards.on_time_percent}% on time` : ''" />
			</div>

			<div class="mt-4 grid gap-4 lg:grid-cols-5">
				<!-- Trend -->
				<div class="card p-4 lg:col-span-3">
					<h2 class="label">Completed per week</h2>
					<div class="mt-3 flex h-40 items-end gap-2">
						<div v-for="w in data.trend" :key="w.week" class="flex h-full flex-1 flex-col items-center justify-end gap-1" :title="`${w.done} done, ${w.on_time} on time`">
							<span class="text-xs font-medium text-slate-600">{{ w.done || "" }}</span>
							<div class="flex w-full max-w-[2.5rem] flex-col justify-end overflow-hidden rounded-t-md bg-slate-100" :style="{ height: barH(w.done) }">
								<div class="bg-emerald-500" :style="{ height: w.done ? (w.on_time * 100) / w.done + '%' : 0 }"></div>
								<div class="bg-amber-400" :style="{ height: w.done ? ((w.done - w.on_time) * 100) / w.done + '%' : 0 }"></div>
							</div>
							<span class="text-[10px] text-slate-400">{{ formatDate(w.week) }}</span>
						</div>
					</div>
					<div class="mt-3 flex gap-4 text-xs text-slate-500">
						<span class="inline-flex items-center gap-1"><span class="h-2.5 w-2.5 rounded-sm bg-emerald-500"></span>On time</span>
						<span class="inline-flex items-center gap-1"><span class="h-2.5 w-2.5 rounded-sm bg-amber-400"></span>Late</span>
					</div>
				</div>

				<!-- Status mix -->
				<div class="card p-4 lg:col-span-2">
					<h2 class="label">Tasks by status</h2>
					<div class="mt-3 space-y-2.5">
						<div v-for="s in statusRows" :key="s.status">
							<div class="mb-1 flex justify-between text-sm"><StatusBadge :status="s.status" /><span class="font-medium">{{ s.count }}</span></div>
							<div class="h-2 overflow-hidden rounded-full bg-slate-100"><div class="h-full rounded-full bg-blue-500" :style="{ width: (s.count * 100) / statusMax + '%' }"></div></div>
						</div>
						<p v-if="!statusRows.length" class="text-sm text-slate-400">No tasks yet.</p>
					</div>
				</div>
			</div>

			<!-- Workload -->
			<div class="card mt-4 overflow-x-auto">
				<h2 class="label p-4 pb-0">Team workload (completed = last 30 days)</h2>
				<table class="w-full min-w-[560px] text-sm">
					<thead class="text-left text-xs uppercase tracking-wide text-slate-500">
						<tr><th class="p-3">Member</th><th class="p-3">Open</th><th class="p-3 text-right">Overdue</th><th class="p-3 text-right">Completed</th><th class="p-3 text-right">On time</th><th class="p-3 text-right">Avg rating</th></tr>
					</thead>
					<tbody class="divide-y divide-slate-100">
						<tr v-for="w in data.workload" :key="w.assigned_to">
							<td class="p-3"><span class="inline-flex items-center gap-2"><Avatar :name="w.full_name" size="xs" />{{ w.full_name || w.assigned_to }}</span></td>
							<td class="p-3">
								<div class="flex items-center gap-2">
									<div class="h-2 w-24 overflow-hidden rounded-full bg-slate-100"><div class="h-full rounded-full bg-blue-500" :style="{ width: (w.open * 100) / workMax + '%' }"></div></div>
									<span>{{ w.open }}</span>
								</div>
							</td>
							<td :class="['p-3 text-right', w.overdue && 'font-semibold text-red-600']">{{ w.overdue }}</td>
							<td class="p-3 text-right">{{ w.done_30 }}</td>
							<td class="p-3 text-right">{{ pct(w.on_time_percent) }}</td>
							<td class="p-3 text-right">{{ w.avg_rating ? "★ " + w.avg_rating : "—" }}</td>
						</tr>
						<tr v-if="!data.workload.length"><td colspan="6" class="p-4 text-center text-slate-400">No activity yet.</td></tr>
					</tbody>
				</table>
			</div>

			<!-- Overdue -->
			<div v-if="data.overdue.length" class="mt-4">
				<h2 class="mb-2 text-xs font-semibold uppercase tracking-wide text-red-600">Overdue tasks</h2>
				<div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
					<TaskCard v-for="t in data.overdue" :key="t.name" :task="t" show-assignee />
				</div>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { call } from "../api";
import { manageableDepts, setDept, store, toastError } from "../store";
import { formatDate } from "../utils";
import StatCard from "../components/StatCard.vue";
import Spinner from "../components/Spinner.vue";
import Avatar from "../components/Avatar.vue";
import StatusBadge from "../components/StatusBadge.vue";
import TaskCard from "../components/TaskCard.vue";
import DeptPicker from "../components/DeptPicker.vue";

const route = useRoute();
const router = useRouter();
const dept = ref(route.params.dept || store.dept || manageableDepts()[0]?.name);
const data = ref(null);
const admin = ref(null);

const ORDER = ["Open", "In Progress", "Changes Requested", "Submitted for Review", "Completed"];
const statusRows = computed(() => (data.value?.by_status || []).slice().sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status)));
const statusMax = computed(() => Math.max(1, ...statusRows.value.map((s) => s.count)));
const workMax = computed(() => Math.max(1, ...(data.value?.workload || []).map((w) => w.open)));
const trendMax = computed(() => Math.max(1, ...(data.value?.trend || []).map((w) => w.done)));

const pct = (v) => (v == null ? "—" : `${v}%`);
const barH = (n) => `${Math.max(4, (n * 100) / trendMax.value)}%`;

function pickDept(d) {
	setDept(d);
	router.replace({ name: "dashboard", params: { dept: d } });
}

onMounted(async () => {
	try {
		const jobs = [dept.value ? call("dashboard.department_summary", { department: dept.value }) : null];
		if (store.boot.is_admin) jobs.push(call("dashboard.admin_summary"));
		const [d, a] = await Promise.all(jobs);
		data.value = d || { cards: {}, by_status: [], workload: [], trend: [], overdue: [] };
		admin.value = a || null;
	} catch (e) {
		toastError(e);
	}
});
</script>

<template>
	<div class="mx-auto max-w-4xl px-4 py-5 sm:px-6">
		<router-link to="/performance" class="btn-ghost -ml-2 mb-3 px-2 py-1"><Icon name="arrow-left" cls="h-4 w-4" />Performance reviews</router-link>

		<Spinner v-if="loading" />
		<Empty v-else-if="error" title="Review not available" :text="error" icon="alert" />

		<template v-else>
			<div class="flex flex-wrap items-center justify-between gap-3">
				<h1 class="text-xl font-bold text-slate-900">{{ editable ? (doc.name ? "Edit review" : "New performance review") : "Performance review" }}</h1>
				<span v-if="doc.status" :class="['chip', chip[doc.status]]">{{ doc.status }}</span>
			</div>

			<!-- Who & when -->
			<div class="card mt-4 p-4 sm:p-5">
				<div v-if="editable" class="grid gap-4 sm:grid-cols-2">
					<div>
						<label class="label">Department</label>
						<select v-model="doc.department" class="input" :disabled="!!doc.name">
							<option v-for="d in depts" :key="d.name" :value="d.name">{{ d.name }}</option>
						</select>
					</div>
					<div>
						<label class="label">Member</label>
						<select v-model="doc.member" class="input" :disabled="!!doc.name">
							<option value="">Choose…</option>
							<option v-for="u in members" :key="u.value" :value="u.value">{{ u.label }}</option>
						</select>
					</div>
					<div class="sm:col-span-2">
						<label class="label">Period</label>
						<div class="mb-2 flex flex-wrap gap-1">
							<button v-for="p in presets" :key="p.label" type="button" class="chip bg-slate-100 py-1 text-slate-700 hover:bg-slate-200" @click="setPeriod(p)">{{ p.label }}</button>
						</div>
						<div class="flex items-center gap-2">
							<input v-model="doc.period_from" type="date" class="input" />
							<span class="text-slate-400">to</span>
							<input v-model="doc.period_to" type="date" class="input" />
						</div>
					</div>
				</div>
				<div v-else class="flex flex-wrap items-center gap-4">
					<Avatar :name="doc.member_name" size="lg" />
					<div>
						<p class="text-lg font-semibold">{{ doc.member_name }}</p>
						<p class="text-sm text-slate-500">{{ doc.department }} · {{ formatDate(doc.period_from) }} – {{ formatDate(doc.period_to) }}</p>
						<p class="text-xs text-slate-400">Reviewed by {{ doc.reviewer_name }}</p>
					</div>
					<div v-if="doc.overall_rating" class="ml-auto text-right">
						<p class="text-3xl font-bold text-amber-500">★ {{ doc.overall_rating }}</p>
						<p class="text-xs text-slate-500">Overall</p>
					</div>
				</div>
			</div>

			<!-- Stats -->
			<div v-if="stats" class="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
				<StatCard label="Assigned" :value="stats.tasks_assigned" />
				<StatCard label="Completed" :value="stats.tasks_completed" tone="text-emerald-600" />
				<StatCard label="On time" :value="stats.tasks_completed ? stats.on_time_percent + '%' : '—'" />
				<StatCard label="Still overdue" :value="stats.overdue_tasks" :tone="stats.overdue_tasks ? 'text-red-600' : 'text-slate-900'" />
				<StatCard label="Avg task rating" :value="stats.avg_task_rating ? '★ ' + stats.avg_task_rating : '—'" tone="text-amber-600" />
			</div>

			<!-- Scores -->
			<div class="card mt-4 p-4 sm:p-5">
				<h2 class="label">Assessment</h2>
				<div class="divide-y divide-slate-100">
					<div v-for="s in scores" :key="s.criterion" class="py-3">
						<div class="flex flex-wrap items-center justify-between gap-2">
							<div>
								<p class="font-medium">{{ s.criterion }}</p>
								<p v-if="s.description" class="text-xs text-slate-500">{{ s.description }}</p>
							</div>
							<Stars v-model="s.score" :readonly="!editable" size="h-7 w-7" />
						</div>
						<input v-if="editable" v-model="s.comment" class="input mt-2" placeholder="Comment (optional)" />
						<p v-else-if="s.comment" class="mt-1 text-sm text-slate-600">{{ s.comment }}</p>
					</div>
				</div>
			</div>

			<div class="card mt-4 space-y-4 p-4 sm:p-5">
				<div v-for="f in textFields" :key="f.key">
					<label class="label">{{ f.label }}</label>
					<textarea v-if="editable" v-model="doc[f.key]" rows="3" class="input" :placeholder="f.placeholder"></textarea>
					<p v-else class="whitespace-pre-line text-sm text-slate-700">{{ doc[f.key] || "—" }}</p>
				</div>
			</div>

			<!-- Acknowledgement -->
			<div v-if="doc.member_acknowledged" class="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
				<p class="font-semibold">Acknowledged by {{ doc.member_name }} on {{ formatDateTime(doc.acknowledged_on) }}</p>
				<p v-if="doc.member_comment" class="mt-1 whitespace-pre-line">“{{ doc.member_comment }}”</p>
			</div>
			<div v-else-if="doc.perms?.can_acknowledge" class="card mt-4 p-4 sm:p-5">
				<h2 class="font-semibold">Acknowledge this review</h2>
				<p class="text-sm text-slate-500">Confirm you have read the review. You can add your own comments.</p>
				<textarea v-model="ackComment" rows="3" class="input mt-3" placeholder="Your comments (optional)"></textarea>
				<button class="btn-primary mt-3" :disabled="busy" @click="acknowledge">I have read this review</button>
			</div>

			<!-- Tasks in period -->
			<details v-if="doc.tasks?.length" class="card mt-4 p-4">
				<summary class="cursor-pointer text-sm font-medium text-slate-600">Tasks in this period ({{ doc.tasks.length }})</summary>
				<ul class="mt-3 divide-y divide-slate-100 text-sm">
					<li v-for="t in doc.tasks" :key="t.name" class="flex items-center gap-3 py-2">
						<router-link :to="{ name: 'task', params: { name: t.name } }" class="min-w-0 flex-1 truncate hover:text-blue-700">{{ t.title }}</router-link>
						<span class="text-xs text-slate-500">{{ formatDate(t.due_date) }}</span>
						<span v-if="t.review_rating" class="text-xs text-amber-600">★ {{ t.review_rating }}</span>
						<StatusBadge :status="t.status" />
					</li>
				</ul>
			</details>

			<!-- Actions -->
			<div class="sticky bottom-16 mt-6 flex flex-wrap justify-end gap-2 rounded-xl border border-slate-200 bg-white/95 p-3 shadow-sm backdrop-blur lg:bottom-4">
				<template v-if="editable">
					<button v-if="doc.name" class="btn-ghost mr-auto text-red-600" :disabled="busy" @click="cancelReview">Delete draft</button>
					<button class="btn-secondary" :disabled="busy || !canSave" @click="save(0)">Save draft</button>
					<button class="btn-primary" :disabled="busy || !canSave || !scored" @click="save(1)">Submit &amp; share with member</button>
				</template>
				<button v-else-if="doc.perms?.can_cancel" class="btn-ghost text-red-600" :disabled="busy" @click="cancelReview">Cancel review</button>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { call } from "../api";
import { manageableDepts, store, toast, toastError } from "../store";
import { formatDate, formatDateTime, isoDate } from "../utils";
import Icon from "../components/Icon.vue";
import Avatar from "../components/Avatar.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";
import Stars from "../components/Stars.vue";
import StatCard from "../components/StatCard.vue";
import StatusBadge from "../components/StatusBadge.vue";

const props = defineProps({ name: String });
const router = useRouter();
const loading = ref(true);
const error = ref("");
const busy = ref(false);
const doc = ref({});
const criteria = ref([]);
const scores = ref([]);
const members = ref([]);
const stats = ref(null);
const ackComment = ref("");

const depts = computed(() => manageableDepts());
const editable = computed(() => (props.name ? !!doc.value.perms?.can_edit : true));
const canSave = computed(() => doc.value.department && doc.value.member && doc.value.period_from && doc.value.period_to);
const scored = computed(() => scores.value.some((s) => s.score));
const chip = { Draft: "bg-slate-100 text-slate-600", Submitted: "bg-blue-100 text-blue-700", Acknowledged: "bg-emerald-100 text-emerald-700", Cancelled: "bg-slate-100 text-slate-400" };
const textFields = [
	{ key: "strengths", label: "Strengths", placeholder: "What went well…" },
	{ key: "improvements", label: "Areas to improve", placeholder: "Where to grow…" },
	{ key: "head_remarks", label: "Overall remarks", placeholder: "Summary and goals for next period…" },
];

const presets = computed(() => {
	const t = new Date();
	const y = t.getFullYear(), m = t.getMonth();
	const q = Math.floor(m / 3);
	const d = (yy, mm, dd) => isoDate(new Date(yy, mm, dd));
	return [
		{ label: "This month", from: d(y, m, 1), to: d(y, m + 1, 0) },
		{ label: "Last month", from: d(y, m - 1, 1), to: d(y, m, 0) },
		{ label: "This quarter", from: d(y, q * 3, 1), to: d(y, q * 3 + 3, 0) },
		{ label: "Last quarter", from: d(y, q * 3 - 3, 1), to: d(y, q * 3, 0) },
		{ label: "This year", from: d(y, 0, 1), to: d(y, 11, 31) },
	];
});

function setPeriod(p) {
	doc.value.period_from = p.from;
	doc.value.period_to = p.to;
}

function buildScores(existing = []) {
	const byName = Object.fromEntries(existing.map((s) => [s.criterion, s]));
	const rows = criteria.value.map((c) => ({ criterion: c.name, description: c.description, score: byName[c.name]?.score || 0, comment: byName[c.name]?.comment || "" }));
	// keep criteria that were scored but later deactivated
	for (const s of existing) if (!rows.find((r) => r.criterion === s.criterion)) rows.push({ criterion: s.criterion, score: s.score, comment: s.comment || "" });
	scores.value = editable.value ? rows : rows.filter((r) => r.score);
}

async function loadMembers() {
	if (!doc.value.department) return (members.value = []);
	const users = await call("tasks.get_assignable_users", { department: doc.value.department });
	members.value = users.filter((u) => u.value !== store.boot.user);
}

async function loadStats() {
	const d = doc.value;
	if (!editable.value) return;
	if (!(d.department && d.member && d.period_from && d.period_to)) return (stats.value = null);
	try {
		stats.value = await call("review.preview_member_stats", { member: d.member, department: d.department, period_from: d.period_from, period_to: d.period_to });
	} catch (e) {
		toastError(e);
	}
}

async function save(submit) {
	if (submit && !confirm("Submit this review? The member will be notified and it can no longer be edited.")) return;
	busy.value = true;
	try {
		const res = await call("review.save_performance_review", {
			data: { ...doc.value, perms: undefined, tasks: undefined, scores: scores.value.filter((s) => s.score), submit },
		});
		toast(submit ? "Review submitted and shared" : "Draft saved");
		if (!props.name) router.replace({ name: "performance-view", params: { name: res.name } });
		else setDoc(res);
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

async function cancelReview() {
	if (!confirm(doc.value.docstatus === 0 ? "Delete this draft?" : "Cancel this review? The member will no longer see it as active.")) return;
	busy.value = true;
	try {
		const res = await call("review.cancel_performance_review", { name: doc.value.name });
		toast(res ? "Review cancelled" : "Draft deleted");
		if (res) setDoc(res);
		else router.push("/performance");
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

async function acknowledge() {
	busy.value = true;
	try {
		setDoc(await call("review.acknowledge_review", { name: doc.value.name, comment: ackComment.value }));
		toast("Thank you — review acknowledged");
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

function setDoc(d) {
	doc.value = d;
	buildScores(d.scores || []);
	stats.value = {
		tasks_assigned: d.tasks_assigned,
		tasks_completed: d.tasks_completed,
		on_time_percent: d.on_time_percent,
		overdue_tasks: d.overdue_tasks,
		avg_task_rating: d.avg_task_rating,
	};
}

watch(() => doc.value.department, (n, o) => {
	if (o !== undefined && n !== o) {
		doc.value.member = "";
		loadMembers();
	}
});
watch(() => [doc.value.member, doc.value.period_from, doc.value.period_to], loadStats);

onMounted(async () => {
	try {
		criteria.value = await call("review.get_criteria");
		if (props.name) {
			setDoc(await call("review.get_performance_review", { name: props.name }));
			if (editable.value) await loadMembers();
		} else {
			const last = presets.value[1];
			doc.value = { department: store.dept || depts.value[0]?.name || "", member: "", period_from: last.from, period_to: last.to, strengths: "", improvements: "", head_remarks: "" };
			buildScores();
			await loadMembers();
		}
	} catch (e) {
		error.value = e.message;
	} finally {
		loading.value = false;
	}
});
</script>

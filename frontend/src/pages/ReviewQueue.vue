<template>
	<div class="mx-auto max-w-4xl px-4 py-5 sm:px-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-bold text-slate-900">Review queue</h1>
				<p class="text-sm text-slate-500">Tasks your team submitted. Approve with a rating or send back with feedback.</p>
			</div>
			<select v-if="depts.length > 1" v-model="dept" class="input w-auto">
				<option value="">All my departments</option>
				<option v-for="d in depts" :key="d.name" :value="d.name">{{ d.name }}</option>
			</select>
		</div>

		<Spinner v-if="loading && !tasks.length" />
		<Empty v-else-if="!tasks.length" title="Nothing to review" text="When members submit tasks, they appear here." icon="star" />

		<div v-else class="mt-4 space-y-3">
			<div v-for="t in tasks" :key="t.name" class="card p-4">
				<div class="flex flex-wrap items-start justify-between gap-3">
					<div class="min-w-0 flex-1">
						<router-link :to="{ name: 'task', params: { name: t.name } }" class="font-semibold text-slate-900 hover:text-blue-700">{{ t.title }}</router-link>
						<div class="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
							<span class="inline-flex items-center gap-1.5"><Avatar :name="t.assigned_to_name" size="xs" />{{ t.assigned_to_name }}</span>
							<span v-if="depts.length > 1">{{ t.department }}</span>
							<span :class="dueLabel(t).cls">{{ dueLabel(t).text }}</span>
							<span v-if="t.checklist_total">Checklist {{ t.checklist_done }}/{{ t.checklist_total }}</span>
							<span>Submitted {{ formatDateTime(t.modified) }}</span>
						</div>
					</div>
					<PriorityBadge :priority="t.priority" />
				</div>

				<div v-if="active === t.name" class="mt-4 space-y-3 border-t border-slate-100 pt-4">
					<div class="flex flex-wrap items-center gap-3">
						<Stars v-model="form.rating" size="h-8 w-8" />
						<span class="text-sm text-slate-500">{{ ["", "Poor", "Needs improvement", "Good", "Very good", "Excellent"][form.rating] }}</span>
					</div>
					<textarea v-model="form.remarks" rows="2" class="input" placeholder="Feedback (required when sending back)"></textarea>
					<div class="flex flex-wrap gap-2">
						<button class="btn-success" :disabled="busy || !form.rating" @click="submit(t, 'approve')"><Icon name="check" cls="h-4 w-4" />Approve</button>
						<button class="btn-secondary" :disabled="busy || !form.remarks.trim()" @click="submit(t, 'changes')">Send back</button>
						<button class="btn-ghost" @click="active = null">Cancel</button>
					</div>
				</div>
				<div v-else class="mt-3 flex gap-2">
					<button class="btn-primary" @click="start(t)">Review</button>
					<router-link :to="{ name: 'task', params: { name: t.name } }" class="btn-ghost">Open details</router-link>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { call } from "../api";
import { manageableDepts, refreshCounts, toast, toastError } from "../store";
import { dueLabel, formatDateTime } from "../utils";
import Icon from "../components/Icon.vue";
import Avatar from "../components/Avatar.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";
import Stars from "../components/Stars.vue";
import PriorityBadge from "../components/PriorityBadge.vue";

const depts = computed(() => manageableDepts());
const dept = ref("");
const tasks = ref([]);
const loading = ref(false);
const busy = ref(false);
const active = ref(null);
const form = reactive({ rating: 4, remarks: "" });

async function load() {
	loading.value = true;
	try {
		tasks.value = await call("review.get_review_queue", { department: dept.value || null });
	} catch (e) {
		toastError(e);
	} finally {
		loading.value = false;
	}
}

function start(t) {
	active.value = t.name;
	form.rating = 4;
	form.remarks = "";
}

async function submit(t, action) {
	busy.value = true;
	try {
		await call("review.review_task", { name: t.name, action, rating: form.rating, remarks: form.remarks });
		toast(action === "approve" ? "Approved" : "Sent back");
		tasks.value = tasks.value.filter((x) => x.name !== t.name);
		active.value = null;
		refreshCounts();
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

watch(dept, load);
onMounted(load);
</script>

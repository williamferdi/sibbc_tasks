<template>
	<div class="mx-auto max-w-5xl px-4 py-5 sm:px-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-bold text-slate-900">Performance reviews</h1>
				<p class="text-sm text-slate-500">{{ isHead ? "Periodic reviews of your team, based on task results and your assessment." : "Reviews shared with you by your department head." }}</p>
			</div>
			<router-link v-if="isHead" :to="{ name: 'performance-new' }" class="btn-primary"><Icon name="plus" cls="h-4 w-4" />New review</router-link>
		</div>

		<div v-if="isHead" class="mt-4 flex gap-1">
			<button :class="['tab', tab === 'team' && 'tab-active']" @click="tab = 'team'">My team</button>
			<button :class="['tab', tab === 'mine' && 'tab-active']" @click="tab = 'mine'">About me</button>
		</div>

		<Spinner v-if="loading" />
		<Empty v-else-if="!rows.length" :title="tab === 'mine' ? 'No reviews yet' : 'No reviews created yet'" :text="tab === 'mine' ? 'When your head shares a review it appears here.' : 'Create a review for a member for a month or quarter.'" icon="award" />
		<div v-else class="card mt-4 divide-y divide-slate-100">
			<router-link v-for="r in rows" :key="r.name" :to="{ name: 'performance-view', params: { name: r.name } }" class="flex flex-wrap items-center gap-3 p-3 hover:bg-slate-50 sm:flex-nowrap">
				<Avatar :name="r.member_name" size="md" />
				<div class="min-w-0 flex-1">
					<p class="truncate font-medium">{{ r.member_name }}</p>
					<p class="text-xs text-slate-500">{{ r.department }} · {{ formatDate(r.period_from) }} – {{ formatDate(r.period_to) }}</p>
				</div>
				<div class="flex items-center gap-4 text-sm">
					<span class="text-slate-500">{{ r.tasks_completed }}/{{ r.tasks_assigned }} done</span>
					<span v-if="r.overall_rating" class="font-semibold text-amber-600">★ {{ r.overall_rating }}</span>
					<span :class="['chip', chip[r.status]]">{{ r.status }}</span>
				</div>
			</router-link>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { call } from "../api";
import { store, toastError } from "../store";
import { formatDate } from "../utils";
import Icon from "../components/Icon.vue";
import Avatar from "../components/Avatar.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";

const isHead = computed(() => store.boot.is_admin || store.boot.is_head);
const tab = ref(isHead.value ? "team" : "mine");
const rows = ref([]);
const loading = ref(false);
const chip = {
	Draft: "bg-slate-100 text-slate-600",
	Submitted: "bg-blue-100 text-blue-700",
	Acknowledged: "bg-emerald-100 text-emerald-700",
	Cancelled: "bg-slate-100 text-slate-400",
};

async function load() {
	loading.value = true;
	try {
		rows.value = await call("review.list_performance_reviews", { mine: tab.value === "mine" ? 1 : 0 });
	} catch (e) {
		toastError(e);
	} finally {
		loading.value = false;
	}
}
watch(tab, load);
onMounted(load);
</script>

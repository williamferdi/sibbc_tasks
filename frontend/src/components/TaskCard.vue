<template>
	<router-link
		:to="{ name: 'task', params: { name: task.name } }"
		:class="['card block p-3 transition hover:border-blue-300 hover:shadow', task.is_overdue && 'border-l-4 border-l-red-500']"
	>
		<div class="flex items-start justify-between gap-2">
			<p class="line-clamp-2 font-medium leading-snug text-slate-900">{{ task.title }}</p>
			<PriorityBadge v-if="task.priority !== 'Medium'" :priority="task.priority" class="shrink-0" />
		</div>
		<div class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs">
			<StatusBadge v-if="showStatus" :status="task.status" />
			<span :class="due.cls" class="inline-flex items-center gap-1"><Icon name="clock" cls="h-3.5 w-3.5" />{{ due.text }}</span>
			<span v-if="task.checklist_total" class="inline-flex items-center gap-1 text-slate-500">
				<Icon name="check-square" cls="h-3.5 w-3.5" />{{ task.checklist_done }}/{{ task.checklist_total }}
			</span>
			<span v-if="task.comment_count" class="inline-flex items-center gap-1 text-slate-500"><Icon name="message" cls="h-3.5 w-3.5" />{{ task.comment_count }}</span>
			<Icon v-if="task.recurrence && task.recurrence !== 'None'" name="repeat" cls="h-3.5 w-3.5 text-slate-400" />
		</div>
		<div v-if="showAssignee || showDept" class="mt-2 flex items-center justify-between gap-2 text-xs text-slate-500">
			<span v-if="showAssignee" class="inline-flex min-w-0 items-center gap-1.5">
				<Avatar :name="task.assigned_to_name || task.assigned_to" size="xs" /><span class="truncate">{{ task.assigned_to_name || task.assigned_to }}</span>
			</span>
			<span v-if="showDept" class="inline-flex items-center gap-1.5 truncate">
				<span class="h-2 w-2 rounded-full" :style="{ background: deptColor(task.department) }"></span>{{ task.department }}
			</span>
		</div>
	</router-link>
</template>
<script setup>
import { computed } from "vue";
import { dueLabel } from "../utils";
import { deptColor } from "../store";
import Icon from "./Icon.vue";
import Avatar from "./Avatar.vue";
import StatusBadge from "./StatusBadge.vue";
import PriorityBadge from "./PriorityBadge.vue";
const props = defineProps({
	task: Object,
	showStatus: { type: Boolean, default: true },
	showAssignee: Boolean,
	showDept: Boolean,
});
const due = computed(() => dueLabel(props.task));
</script>

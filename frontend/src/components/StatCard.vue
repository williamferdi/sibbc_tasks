<template>
	<component :is="to ? 'router-link' : 'div'" :to="to" :class="['card block p-4', to && 'hover:border-blue-300']">
		<div class="flex items-center justify-between">
			<span class="text-xs font-medium uppercase tracking-wide text-slate-500">{{ label }}</span>
			<Icon v-if="icon" :name="icon" :cls="`h-4 w-4 ${tone}`" />
		</div>
		<div :class="['mt-1 text-2xl font-bold', tone]">{{ value ?? "—" }}</div>
		<div v-if="hint" class="mt-0.5 text-xs text-slate-500">{{ hint }}</div>
	</component>
</template>
<script setup>
import Icon from "./Icon.vue";
defineProps({ label: String, value: [Number, String], hint: String, icon: String, to: [String, Object], tone: { type: String, default: "text-slate-900" } });
</script>

<template>
	<div class="flex flex-col items-center justify-center px-6 py-14 text-center">
		<div class="mb-3 rounded-full bg-slate-100 p-3 text-slate-400"><Icon :name="icon" cls="h-7 w-7" /></div>
		<p class="font-medium text-slate-700">{{ title }}</p>
		<p v-if="text" class="mt-1 max-w-sm text-sm text-slate-500">{{ text }}</p>
		<div class="mt-4"><slot /></div>
	</div>
</template>
<script setup>
import Icon from "./Icon.vue";
defineProps({ title: String, text: String, icon: { type: String, default: "inbox" } });
</script>

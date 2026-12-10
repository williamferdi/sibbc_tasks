<template>
	<Teleport to="body">
		<div v-if="open" class="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/40 sm:items-center sm:p-4" @mousedown.self="$emit('close')">
			<div :class="['flex max-h-[92vh] w-full flex-col rounded-t-2xl bg-white shadow-xl sm:rounded-2xl', width]" role="dialog" aria-modal="true">
				<div class="flex items-center justify-between border-b border-slate-100 px-5 py-4">
					<h2 class="text-base font-semibold text-slate-900">{{ title }}</h2>
					<button class="btn-ghost -mr-2 p-1.5" aria-label="Close" @click="$emit('close')"><Icon name="x" /></button>
				</div>
				<div class="overflow-y-auto px-5 py-4"><slot /></div>
				<div v-if="$slots.footer" class="flex justify-end gap-2 border-t border-slate-100 px-5 py-3"><slot name="footer" /></div>
			</div>
		</div>
	</Teleport>
</template>
<script setup>
import Icon from "./Icon.vue";
defineProps({ open: Boolean, title: String, width: { type: String, default: "sm:max-w-lg" } });
defineEmits(["close"]);
</script>

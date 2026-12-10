<template>
	<select v-if="depts.length > 1" class="input w-auto py-1.5" :value="modelValue" @change="$emit('update:modelValue', $event.target.value)">
		<option v-for="d in depts" :key="d.name" :value="d.name">{{ d.name }}</option>
	</select>
	<span v-else-if="depts.length" class="inline-flex items-center gap-2 text-sm font-medium text-slate-700">
		<span class="h-2.5 w-2.5 rounded-full" :style="{ background: depts[0].color || '#64748b' }"></span>{{ depts[0].name }}
	</span>
</template>
<script setup>
import { computed } from "vue";
import { manageableDepts } from "../store";
defineProps({ modelValue: String });
defineEmits(["update:modelValue"]);
const depts = computed(() => manageableDepts());
</script>

<template>
	<div class="relative">
		<input
			v-model="text"
			class="input"
			placeholder="Search by name or email…"
			@input="search"
			@focus="search"
			@blur="close"
		/>
		<div v-if="results.length" class="absolute z-10 mt-1 w-full rounded-lg border border-slate-200 bg-white text-sm shadow-lg">
			<button v-for="r in results" :key="r.value" type="button" class="block w-full px-3 py-2 text-left hover:bg-slate-50" @mousedown.prevent="pick(r)">
				<span class="font-medium">{{ r.label }}</span> <span class="text-slate-500">{{ r.value }}</span>
			</button>
		</div>
	</div>
</template>

<script setup>
import { ref, watch } from "vue";
import { call } from "../api";

const props = defineProps({ modelValue: String, label: String });
const emit = defineEmits(["update:modelValue"]);
const text = ref(props.label ? `${props.label} (${props.modelValue})` : props.modelValue || "");
const results = ref([]);
let timer;

watch(
	() => props.modelValue,
	(v) => {
		if (!v) text.value = "";
	}
);

function search() {
	clearTimeout(timer);
	const q = text.value.trim();
	if (q.length < 3) return (results.value = []);
	timer = setTimeout(async () => {
		try {
			results.value = await call("members.search_users", { txt: q });
		} catch {
			results.value = [];
		}
	}, 250);
}

function pick(r) {
	text.value = `${r.label || r.value} (${r.value})`;
	emit("update:modelValue", r.value);
	results.value = [];
}

function close() {
	setTimeout(() => (results.value = []), 150);
}
</script>

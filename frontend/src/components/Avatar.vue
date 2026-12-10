<template>
	<span :class="['inline-flex shrink-0 items-center justify-center overflow-hidden rounded-full bg-blue-100 font-semibold text-blue-700', sizeCls]" :title="name">
		<img v-if="image" :src="image" class="h-full w-full object-cover" alt="" />
		<template v-else>{{ initials(name) }}</template>
	</span>
</template>
<script setup>
import { computed } from "vue";
import { initials } from "../utils";
const props = defineProps({ name: String, image: String, size: { type: String, default: "sm" } });
const sizeCls = computed(() => ({ xs: "h-5 w-5 text-[10px]", sm: "h-7 w-7 text-xs", md: "h-9 w-9 text-sm", lg: "h-12 w-12 text-base" })[props.size]);
</script>

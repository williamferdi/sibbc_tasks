<template>
	<span class="inline-flex items-center gap-0.5">
		<button
			v-for="n in 5"
			:key="n"
			type="button"
			:disabled="readonly"
			:class="['transition', readonly ? 'cursor-default' : 'hover:scale-110']"
			:aria-label="`${n} star${n > 1 ? 's' : ''}`"
			@click="$emit('update:modelValue', n)"
		>
			<svg :class="size" viewBox="0 0 24 24" :fill="n <= (modelValue || 0) ? '#f59e0b' : 'none'" :stroke="n <= (modelValue || 0) ? '#f59e0b' : '#cbd5e1'" stroke-width="2">
				<path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
			</svg>
		</button>
	</span>
</template>
<script setup>
defineProps({ modelValue: Number, readonly: Boolean, size: { type: String, default: "h-6 w-6" } });
defineEmits(["update:modelValue"]);
</script>

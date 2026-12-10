<template>
	<span :class="['chip', STATUS_STYLE[status] || 'bg-slate-100 text-slate-600']">{{ statusLabel(status) }}</span>
</template>
<script setup>
import { STATUS_STYLE, statusLabel } from "../utils";
defineProps({ status: String });
</script>

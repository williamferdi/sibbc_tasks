<template>
	<span :class="['chip', PRIORITY_STYLE[priority]]">{{ priority }}</span>
</template>
<script setup>
import { PRIORITY_STYLE } from "../utils";
defineProps({ priority: String });
</script>

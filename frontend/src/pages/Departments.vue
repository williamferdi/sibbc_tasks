<template>
	<div class="mx-auto max-w-5xl px-4 py-5 sm:px-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-bold text-slate-900">Departments</h1>
				<p class="text-sm text-slate-500">Create departments and choose who leads them. Heads then manage their own team.</p>
			</div>
			<button class="btn-primary" @click="openForm()"><Icon name="plus" cls="h-4 w-4" />New department</button>
		</div>

		<Spinner v-if="loading" />
		<Empty v-else-if="!rows.length" title="No departments yet" text="Start by creating your first department." icon="building" />
		<div v-else class="mt-4 grid gap-3 sm:grid-cols-2">
			<div v-for="d in rows" :key="d.name" :class="['card p-4', !d.is_active && 'opacity-60']">
				<div class="flex items-start justify-between gap-2">
					<div class="flex items-center gap-2">
						<span class="h-3 w-3 rounded-full" :style="{ background: d.color || '#64748b' }"></span>
						<p class="font-semibold">{{ d.name }}</p>
						<span v-if="d.code" class="chip bg-slate-100 text-slate-600">{{ d.code }}</span>
						<span v-if="!d.is_active" class="chip bg-slate-100">Inactive</span>
					</div>
					<button class="btn-ghost p-1.5" @click="openForm(d)"><Icon name="edit" cls="h-4 w-4" /></button>
				</div>
				<p class="mt-2 text-sm"><span class="text-slate-500">Head:</span> {{ d.head_name || d.head }}</p>
				<p v-if="d.deputies.length" class="text-sm"><span class="text-slate-500">Deputies:</span> {{ d.deputies.map((x) => x.full_name || x.user).join(", ") }}</p>
				<p class="mt-1 text-xs text-slate-500">{{ d.members }} active member(s)</p>
			</div>
		</div>

		<Modal :open="form.open" :title="form.name ? 'Edit department' : 'New department'" @close="form.open = false">
			<div class="space-y-4">
				<div class="grid gap-4 sm:grid-cols-3">
					<div class="sm:col-span-2">
						<label class="label">Name *</label>
						<input v-model.trim="form.department_name" class="input" :disabled="!!form.name" placeholder="e.g. Finance" />
					</div>
					<div><label class="label">Short code</label><input v-model.trim="form.code" class="input" placeholder="FIN" /></div>
				</div>
				<div>
					<label class="label">Department head *</label>
					<UserSearch v-model="form.head" :label="form.head_name" />
				</div>
				<div>
					<label class="label">Deputy heads</label>
					<div v-for="(u, i) in form.deputies" :key="i" class="mb-2 flex gap-2">
						<UserSearch v-model="form.deputies[i]" class="flex-1" />
						<button class="btn-ghost p-2" @click="form.deputies.splice(i, 1)"><Icon name="x" cls="h-4 w-4" /></button>
					</div>
					<button class="btn-ghost px-2 py-1 text-xs" @click="form.deputies.push('')"><Icon name="plus" cls="h-3.5 w-3.5" />Add deputy</button>
				</div>
				<div class="grid gap-4 sm:grid-cols-2">
					<div>
						<label class="label">Color</label>
						<div class="flex flex-wrap gap-1.5">
							<button v-for="c in colors" :key="c" type="button" :class="['h-7 w-7 rounded-full ring-offset-2', form.color === c && 'ring-2 ring-slate-900']" :style="{ background: c }" @click="form.color = c"></button>
						</div>
					</div>
					<label class="flex items-center gap-2 self-end text-sm"><input v-model="form.is_active" type="checkbox" class="h-4 w-4 rounded" />Active</label>
				</div>
				<div><label class="label">Description</label><textarea v-model="form.description" rows="2" class="input"></textarea></div>
				<p class="text-xs text-slate-500">The head must already have a login. New people can be added as members by the head from the Team page, or by an administrator in the ERP desk.</p>
			</div>
			<template #footer>
				<button class="btn-secondary" @click="form.open = false">Cancel</button>
				<button class="btn-primary" :disabled="busy || !form.department_name || !form.head" @click="save">Save</button>
			</template>
		</Modal>
	</div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { call } from "../api";
import { loadBoot, toast, toastError } from "../store";
import Icon from "../components/Icon.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";
import Modal from "../components/Modal.vue";
import UserSearch from "../components/UserSearch.vue";

const rows = ref([]);
const loading = ref(true);
const busy = ref(false);
const form = reactive({ open: false });
const colors = ["#2563eb", "#0891b2", "#059669", "#65a30d", "#d97706", "#dc2626", "#db2777", "#7c3aed", "#475569"];

async function load() {
	try {
		rows.value = await call("departments.list_departments");
	} catch (e) {
		toastError(e);
	} finally {
		loading.value = false;
	}
}

function openForm(d) {
	Object.assign(form, {
		open: true,
		name: d?.name || null,
		department_name: d?.department_name || "",
		code: d?.code || "",
		head: d?.head || "",
		head_name: d?.head_name || "",
		color: d?.color || colors[0],
		is_active: d ? !!d.is_active : true,
		description: d?.description || "",
		deputies: (d?.deputies || []).map((x) => x.user),
	});
}

async function save() {
	busy.value = true;
	try {
		await call("departments.save_department", {
			data: { ...form, open: undefined, head_name: undefined, is_active: form.is_active ? 1 : 0, deputies: form.deputies.filter(Boolean) },
		});
		toast("Department saved");
		form.open = false;
		await Promise.all([load(), loadBoot()]);
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

onMounted(load);
</script>

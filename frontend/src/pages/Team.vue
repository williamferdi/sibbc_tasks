<template>
	<div class="mx-auto max-w-5xl px-4 py-5 sm:px-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div class="flex flex-wrap items-center gap-3">
				<h1 class="text-xl font-bold text-slate-900">Team</h1>
				<DeptPicker :model-value="dept" @update:model-value="changeDept" />
			</div>
			<button class="btn-primary" @click="openAdd"><Icon name="plus" cls="h-4 w-4" />Add member</button>
		</div>

		<p v-if="heads.length" class="mt-2 text-sm text-slate-500">Head{{ heads.length > 1 ? "s" : "" }}: {{ heads.map((h) => h.full_name).join(", ") }}</p>

		<Spinner v-if="loading && !members.length" />
		<Empty v-else-if="!members.length" title="No members yet" text="Add the people in your department so you can assign them tasks." icon="users">
			<button class="btn-primary" @click="openAdd">Add first member</button>
		</Empty>

		<div v-else class="card mt-4 divide-y divide-slate-100">
			<div v-for="m in members" :key="m.name" :class="['flex flex-wrap items-center gap-3 p-3 sm:flex-nowrap', !m.is_active && 'opacity-50']">
				<Avatar :name="m.full_name || m.user" :image="m.user_image" size="md" />
				<div class="min-w-0 flex-1">
					<p class="truncate font-medium">{{ m.full_name || m.user }} <span v-if="m.role_in_dept === 'Coordinator'" class="chip ml-1 bg-violet-100 text-violet-700">Coordinator</span><span v-if="!m.is_active" class="chip ml-1 bg-slate-100">Inactive</span></p>
					<p class="truncate text-xs text-slate-500">{{ [m.designation, m.user].filter(Boolean).join(" · ") }}</p>
				</div>
				<div class="flex gap-4 text-center text-xs">
					<div><p class="text-base font-semibold">{{ m.open_tasks }}</p><p class="text-slate-500">Open</p></div>
					<div><p :class="['text-base font-semibold', m.overdue && 'text-red-600']">{{ m.overdue }}</p><p class="text-slate-500">Overdue</p></div>
					<div><p class="text-base font-semibold text-emerald-600">{{ m.done_this_month }}</p><p class="text-slate-500">Done (month)</p></div>
				</div>
				<div class="flex gap-1">
					<router-link :to="{ name: 'board', params: { dept } }" class="btn-ghost px-2 text-xs" @click="setDept(dept)">Tasks</router-link>
					<button class="btn-ghost p-2" title="Edit" @click="openEdit(m)"><Icon name="edit" cls="h-4 w-4" /></button>
				</div>
			</div>
		</div>
		<label class="mt-3 flex items-center gap-2 text-sm text-slate-500"><input v-model="showInactive" type="checkbox" class="h-4 w-4 rounded" />Show inactive members</label>

		<!-- Add member -->
		<Modal :open="add.open" title="Add member" @close="add.open = false">
			<form class="space-y-4" @submit.prevent="saveAdd">
				<div>
					<label class="label">Email *</label>
					<input v-model.trim="add.email" type="email" class="input" placeholder="name@sibbc.org" required @input="searchUsers" />
					<div v-if="suggestions.length" class="mt-1 rounded-lg border border-slate-200 bg-white text-sm shadow-sm">
						<button v-for="s in suggestions" :key="s.value" type="button" class="block w-full px-3 py-2 text-left hover:bg-slate-50" @click="pick(s)">
							<span class="font-medium">{{ s.label }}</span> <span class="text-slate-500">{{ s.value }}</span>
						</button>
					</div>
					<p class="mt-1 text-xs text-slate-500">If this person already has an ERP account it will be linked. Otherwise a new login is created and they get an email to set their password.</p>
				</div>
				<div>
					<label class="label">Full name {{ add.existing ? "" : "*" }}</label>
					<input v-model.trim="add.full_name" class="input" :disabled="add.existing" />
				</div>
				<div class="grid gap-4 sm:grid-cols-2">
					<div><label class="label">Designation</label><input v-model.trim="add.designation" class="input" placeholder="e.g. Accountant" /></div>
					<div>
						<label class="label">Role</label>
						<select v-model="add.role_in_dept" class="input"><option>Member</option><option>Coordinator</option></select>
					</div>
					<div><label class="label">Mobile</label><input v-model.trim="add.mobile_no" class="input" /></div>
				</div>
				<label v-if="!add.existing" class="flex items-center gap-2 text-sm"><input v-model="add.send_welcome" type="checkbox" class="h-4 w-4 rounded" />Send welcome email with login link</label>
			</form>
			<template #footer>
				<button class="btn-secondary" @click="add.open = false">Cancel</button>
				<button class="btn-primary" :disabled="busy || !add.email || (!add.existing && !add.full_name)" @click="saveAdd">{{ busy ? "Adding…" : "Add member" }}</button>
			</template>
		</Modal>

		<!-- Edit member -->
		<Modal :open="!!edit" :title="edit ? edit.full_name || edit.user : ''" @close="edit = null">
			<div v-if="edit" class="space-y-4">
				<div class="grid gap-4 sm:grid-cols-2">
					<div><label class="label">Designation</label><input v-model.trim="edit.designation" class="input" /></div>
					<div>
						<label class="label">Role</label>
						<select v-model="edit.role_in_dept" class="input"><option>Member</option><option>Coordinator</option></select>
					</div>
					<div><label class="label">Mobile</label><input v-model.trim="edit.mobile_no" class="input" /></div>
				</div>
				<div v-if="edit.is_active && edit.open_tasks" class="rounded-lg border border-slate-200 p-3">
					<p class="text-sm font-medium">Reassign {{ edit.open_tasks }} open task(s)</p>
					<div class="mt-2 flex gap-2">
						<select v-model="reassignTo" class="input">
							<option value="">Choose a person…</option>
							<option v-for="u in otherUsers" :key="u.value" :value="u.value">{{ u.label }}</option>
						</select>
						<button class="btn-secondary" :disabled="!reassignTo || busy" @click="reassign">Reassign</button>
					</div>
				</div>
			</div>
			<template #footer>
				<button v-if="edit?.is_active" class="btn-ghost mr-auto text-red-600" :disabled="busy" @click="setActive(0)">Deactivate</button>
				<button v-else class="btn-ghost mr-auto text-emerald-700" :disabled="busy" @click="setActive(1)">Reactivate</button>
				<button class="btn-secondary" @click="edit = null">Cancel</button>
				<button class="btn-primary" :disabled="busy" @click="saveEdit">Save</button>
			</template>
		</Modal>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { call } from "../api";
import { manageableDepts, setDept, store, toast, toastError } from "../store";
import Icon from "../components/Icon.vue";
import Avatar from "../components/Avatar.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";
import Modal from "../components/Modal.vue";
import DeptPicker from "../components/DeptPicker.vue";

const route = useRoute();
const router = useRouter();
const dept = ref(route.params.dept || store.dept || manageableDepts()[0]?.name);
const members = ref([]);
const heads = ref([]);
const loading = ref(false);
const busy = ref(false);
const showInactive = ref(false);
const suggestions = ref([]);
const edit = ref(null);
const reassignTo = ref("");
const add = reactive({ open: false });

const otherUsers = computed(() => [
	...members.value.filter((m) => m.is_active && m.user !== edit.value?.user).map((m) => ({ value: m.user, label: m.full_name || m.user })),
	...heads.value.filter((h) => h.user !== edit.value?.user).map((h) => ({ value: h.user, label: `${h.full_name} (head)` })),
]);

function changeDept(d) {
	setDept(d);
	router.replace({ name: "team", params: { dept: d } });
}

async function load() {
	if (!dept.value) return;
	loading.value = true;
	try {
		const res = await call("members.list_members", { department: dept.value, include_inactive: showInactive.value ? 1 : 0 });
		members.value = res.members;
		heads.value = res.heads;
	} catch (e) {
		toastError(e);
	} finally {
		loading.value = false;
	}
}

function openAdd() {
	Object.assign(add, { open: true, email: "", full_name: "", designation: "", role_in_dept: "Member", mobile_no: "", send_welcome: true, existing: false });
	suggestions.value = [];
}

let searchTimer;
function searchUsers() {
	add.existing = false;
	clearTimeout(searchTimer);
	if (add.email.length < 3) return (suggestions.value = []);
	searchTimer = setTimeout(async () => {
		try {
			suggestions.value = await call("members.search_users", { txt: add.email });
		} catch {
			suggestions.value = [];
		}
	}, 300);
}
function pick(s) {
	add.email = s.value;
	add.full_name = s.label;
	add.existing = true;
	suggestions.value = [];
}

async function saveAdd() {
	busy.value = true;
	try {
		const res = await call("members.add_member", {
			department: dept.value,
			email: add.email,
			full_name: add.full_name,
			designation: add.designation,
			role_in_dept: add.role_in_dept,
			mobile_no: add.mobile_no,
			send_welcome: add.send_welcome ? 1 : 0,
		});
		toast(res.user_created ? "Member added — login created" : "Member added");
		add.open = false;
		load();
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

function openEdit(m) {
	edit.value = { ...m };
	reassignTo.value = "";
}

async function saveEdit() {
	busy.value = true;
	try {
		await call("members.update_member", { name: edit.value.name, designation: edit.value.designation || "", role_in_dept: edit.value.role_in_dept, mobile_no: edit.value.mobile_no || "" });
		toast("Saved");
		edit.value = null;
		load();
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

async function setActive(active) {
	if (confirm(active ? "Reactivate this member?" : "Deactivate this member? They will lose access to this department's tasks.")) {
		busy.value = true;
		try {
			await call("members.update_member", { name: edit.value.name, is_active: active });
			toast(active ? "Reactivated" : "Deactivated");
			edit.value = null;
			load();
		} catch (e) {
			toastError(e);
		} finally {
			busy.value = false;
		}
	}
}

async function reassign() {
	busy.value = true;
	try {
		const n = await call("members.reassign_open_tasks", { department: dept.value, from_user: edit.value.user, to_user: reassignTo.value });
		toast(`${n} task(s) reassigned`);
		edit.value.open_tasks = 0;
		load();
	} catch (e) {
		toastError(e);
	} finally {
		busy.value = false;
	}
}

watch(showInactive, load);
onMounted(load);
</script>

<template>
	<Modal :open="open" :title="task ? 'Edit task' : 'New task'" @close="$emit('close')">
		<form class="space-y-4" @submit.prevent="save">
			<div>
				<label class="label">Title *</label>
				<input ref="titleInput" v-model.trim="form.title" class="input" maxlength="200" placeholder="What needs to be done?" required />
			</div>
			<div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
				<div>
					<label class="label">Department *</label>
					<select v-model="form.department" class="input" required :disabled="!!task && !canMove">
						<option v-for="d in departments" :key="d.name" :value="d.name">{{ d.name }}</option>
					</select>
				</div>
				<div>
					<label class="label">Assign to *</label>
					<select v-model="form.assigned_to" class="input" required :disabled="!!task && !canMove">
						<option v-for="u in users" :key="u.value" :value="u.value">{{ u.label }}</option>
					</select>
				</div>
				<div>
					<label class="label">Due date</label>
					<input v-model="form.due_date" type="date" class="input" :min="form.start_date || undefined" />
					<div class="mt-1.5 flex flex-wrap gap-1">
						<button v-for="q in quickDates" :key="q.label" type="button" class="chip bg-slate-100 text-slate-600 hover:bg-slate-200" @click="form.due_date = q.value">{{ q.label }}</button>
					</div>
				</div>
				<div>
					<label class="label">Priority</label>
					<div class="grid grid-cols-4 gap-1">
						<button
							v-for="p in ['Low', 'Medium', 'High', 'Urgent']"
							:key="p"
							type="button"
							:class="['rounded-lg border px-1 py-2 text-xs font-medium', form.priority === p ? 'border-blue-600 bg-blue-50 text-blue-700' : 'border-slate-200 text-slate-600 hover:bg-slate-50']"
							@click="form.priority = p"
						>{{ p }}</button>
					</div>
				</div>
			</div>
			<div>
				<label class="label">Description</label>
				<textarea v-model="form.description" rows="4" class="input" placeholder="Details, links, expected outcome…"></textarea>
			</div>
			<div v-if="!task">
				<label class="label">Checklist (one item per line)</label>
				<textarea v-model="checklistText" rows="3" class="input" placeholder="Step 1&#10;Step 2"></textarea>
			</div>
			<details class="rounded-lg border border-slate-200 px-3 py-2" :open="!!task">
				<summary class="cursor-pointer text-sm font-medium text-slate-600">More options</summary>
				<div class="mt-3 grid grid-cols-1 gap-4 sm:grid-cols-2">
					<div>
						<label class="label">Start date</label>
						<input v-model="form.start_date" type="date" class="input" />
					</div>
					<div>
						<label class="label">Repeat</label>
						<select v-model="form.recurrence" class="input">
							<option>None</option><option>Daily</option><option>Weekly</option><option>Monthly</option>
						</select>
					</div>
					<label v-if="isManager" class="flex items-center gap-2 text-sm sm:col-span-2">
						<input v-model="form.requires_review" type="checkbox" class="h-4 w-4 rounded border-slate-300" />
						Needs my review before it counts as complete
					</label>
				</div>
			</details>
		</form>
		<template #footer>
			<button class="btn-secondary" @click="$emit('close')">Cancel</button>
			<button class="btn-primary" :disabled="saving || !form.title || !form.department || !form.assigned_to" @click="save">
				{{ saving ? "Saving…" : task ? "Save changes" : "Create task" }}
			</button>
		</template>
	</Modal>
</template>
<script setup>
import { computed, nextTick, reactive, ref, watch } from "vue";
import { call } from "../api";
import { store, memberDepts, toast, toastError } from "../store";
import { addDays, isoDate } from "../utils";
import Modal from "./Modal.vue";

const props = defineProps({ open: Boolean, task: Object, department: String, assignee: String });
const emit = defineEmits(["close", "saved"]);

const form = reactive({});
const users = ref([]);
const checklistText = ref("");
const saving = ref(false);
const titleInput = ref(null);

const departments = computed(() => {
	const all = memberDepts();
	if (store.boot?.settings?.allow_member_task_creation) return all;
	return all.filter((d) => d.can_manage);
});
const isManager = computed(() => !!store.boot?.departments?.find((d) => d.name === form.department)?.can_manage);
const canMove = computed(() => isManager.value);

const quickDates = computed(() => {
	const t = new Date();
	const friday = addDays(t, (5 - t.getDay() + 7) % 7 || 7);
	return [
		{ label: "Today", value: isoDate(t) },
		{ label: "Tomorrow", value: isoDate(addDays(t, 1)) },
		{ label: "Friday", value: isoDate(friday) },
		{ label: "+1 week", value: isoDate(addDays(t, 7)) },
	];
});

function reset() {
	const t = props.task;
	Object.assign(form, {
		title: t?.title || "",
		department: t?.department || props.department || store.dept || departments.value[0]?.name || "",
		assigned_to: t?.assigned_to || props.assignee || "",
		due_date: t?.due_date || "",
		start_date: t?.start_date || isoDate(),
		priority: t?.priority || "Medium",
		description: t ? htmlToText(t.description) : "",
		recurrence: t?.recurrence || "None",
		requires_review: t ? !!t.requires_review : !!store.boot?.settings?.require_review_by_default,
	});
	checklistText.value = "";
}

function htmlToText(html) {
	if (!html) return "";
	const div = document.createElement("div");
	div.innerHTML = html.replace(/<br\s*\/?>/gi, "\n").replace(/<\/p>/gi, "\n");
	return div.textContent.trim();
}

function textToHtml(text) {
	if (!text) return "";
	const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
	return text
		.split(/\n{2,}/)
		.map((p) => `<p>${esc(p).replace(/\n/g, "<br>")}</p>`)
		.join("");
}

async function loadUsers() {
	if (!form.department) return (users.value = []);
	try {
		users.value = await call("tasks.get_assignable_users", { department: form.department });
		if (!users.value.find((u) => u.value === form.assigned_to)) {
			form.assigned_to = isManager.value ? "" : store.boot.user;
			if (users.value.length === 1) form.assigned_to = users.value[0].value;
		}
	} catch (e) {
		toastError(e);
	}
}

watch(
	() => props.open,
	async (o) => {
		if (!o) return;
		reset();
		await loadUsers();
		nextTick(() => titleInput.value?.focus());
	}
);
watch(() => form.department, (n, o) => o !== undefined && n !== o && loadUsers());

async function save() {
	if (!form.title || !form.department || !form.assigned_to) return;
	saving.value = true;
	const data = { ...form, description: textToHtml(form.description), requires_review: form.requires_review ? 1 : 0 };
	try {
		if (props.task) {
			const res = await call("tasks.update_task", { name: props.task.name, data });
			toast("Task updated");
			emit("saved", res);
		} else {
			data.checklist = checklistText.value.split("\n").map((s) => s.trim()).filter(Boolean);
			const name = await call("tasks.create_task", { data });
			toast("Task created");
			emit("saved", name);
		}
		emit("close");
	} catch (e) {
		toastError(e);
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<div class="mx-auto max-w-5xl px-4 py-5 sm:px-6">
		<button class="btn-ghost -ml-2 mb-3 px-2 py-1" @click="goBack"><Icon name="arrow-left" cls="h-4 w-4" />Back</button>

		<Spinner v-if="!task && !error" />
		<Empty v-else-if="error" title="Task not available" :text="error" icon="alert" />

		<template v-else>
			<!-- Header -->
			<div class="card p-4 sm:p-5">
				<div class="flex flex-wrap items-center gap-2 text-xs">
					<StatusBadge :status="task.status" />
					<PriorityBadge :priority="task.priority" />
					<span class="inline-flex items-center gap-1.5 text-slate-500">
						<span class="h-2 w-2 rounded-full" :style="{ background: task.department_color || '#64748b' }"></span>{{ task.department }}
					</span>
					<span class="text-slate-400">{{ task.name }}</span>
				</div>
				<h1 class="mt-2 text-xl font-bold leading-snug text-slate-900">{{ task.title }}</h1>
				<div class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm">
					<span :class="due.cls" class="inline-flex items-center gap-1"><Icon name="clock" cls="h-4 w-4" />{{ due.text }}</span>
					<span v-if="task.recurrence && task.recurrence !== 'None'" class="inline-flex items-center gap-1 text-slate-500"><Icon name="repeat" cls="h-4 w-4" />Repeats {{ task.recurrence.toLowerCase() }}</span>
					<span v-if="task.requires_review" class="inline-flex items-center gap-1 text-slate-500"><Icon name="star" cls="h-4 w-4" />Needs head review</span>
				</div>

				<!-- Banner for changes requested -->
				<div v-if="task.status === 'Changes Requested' && task.review_remarks" class="mt-4 rounded-lg border border-orange-200 bg-orange-50 p-3 text-sm text-orange-900">
					<p class="font-semibold">Changes requested</p>
					<p class="mt-0.5 whitespace-pre-line">{{ task.review_remarks }}</p>
				</div>
				<div v-if="task.status === 'Completed' && task.review_rating" class="mt-4 flex flex-wrap items-center gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
					<Stars :model-value="task.review_rating" readonly size="h-5 w-5" />
					<span>Approved by {{ lastReviewer }}</span>
					<span v-if="task.review_remarks" class="w-full whitespace-pre-line text-emerald-800">“{{ task.review_remarks }}”</span>
				</div>

				<!-- Actions -->
				<div class="mt-4 flex flex-wrap gap-2">
					<button v-if="task.perms.can_review" class="btn-success" @click="openReview('approve')"><Icon name="check" cls="h-4 w-4" />Approve</button>
					<button v-if="task.perms.can_review" class="btn-secondary" @click="openReview('changes')">Request changes</button>
					<button
						v-for="s in primaryStatuses"
						:key="s"
						:class="s === 'Cancelled' ? 'btn-ghost text-red-600' : s === 'Submitted for Review' || s === 'Completed' ? 'btn-primary' : 'btn-secondary'"
						:disabled="busy"
						@click="setStatus(s)"
					>{{ STATUS_ACTION[s] || s }}</button>
					<span class="flex-1"></span>
					<button v-if="task.perms.can_edit" class="btn-ghost" @click="formOpen = true"><Icon name="edit" cls="h-4 w-4" />Edit</button>
					<button v-if="task.perms.can_delete && ['Open', 'Cancelled'].includes(task.status)" class="btn-ghost text-red-600" @click="remove"><Icon name="trash" cls="h-4 w-4" /></button>
				</div>
			</div>

			<div class="mt-4 grid gap-4 lg:grid-cols-3">
				<div class="space-y-4 lg:col-span-2">
					<!-- Description -->
					<div class="card p-4 sm:p-5">
						<h2 class="label">Description</h2>
						<div v-if="task.description" class="prose-sm text-sm leading-relaxed text-slate-700" v-html="task.description"></div>
						<p v-else class="text-sm text-slate-400">No description.</p>
					</div>

					<!-- Checklist -->
					<div class="card p-4 sm:p-5">
						<div class="mb-2 flex items-center justify-between">
							<h2 class="label !mb-0">Checklist</h2>
							<span v-if="task.checklist.length" class="text-xs text-slate-500">{{ doneCount }}/{{ task.checklist.length }}</span>
						</div>
						<div v-if="task.checklist.length" class="mb-3 h-1.5 overflow-hidden rounded-full bg-slate-100">
							<div class="h-full rounded-full bg-emerald-500 transition-all" :style="{ width: (doneCount * 100) / task.checklist.length + '%' }"></div>
						</div>
						<ul class="divide-y divide-slate-100">
							<li v-for="row in task.checklist" :key="row.name" class="group flex items-center gap-3 py-2">
								<input
									type="checkbox"
									class="h-5 w-5 shrink-0 rounded border-slate-300 text-emerald-600"
									:checked="!!row.is_done"
									:disabled="!task.perms.can_edit_checklist || busy"
									@change="toggleItem(row, $event.target.checked)"
								/>
								<span :class="['flex-1 text-sm', row.is_done && 'text-slate-400 line-through']">{{ row.item }}</span>
								<button v-if="task.perms.can_edit_checklist" class="invisible text-slate-400 hover:text-red-600 group-hover:visible" @click="deleteItem(row)"><Icon name="x" cls="h-4 w-4" /></button>
							</li>
						</ul>
						<form v-if="task.perms.can_edit_checklist" class="mt-2 flex gap-2" @submit.prevent="addItem">
							<input v-model="newItem" class="input" placeholder="Add an item…" maxlength="140" />
							<button class="btn-secondary" :disabled="!newItem.trim()">Add</button>
						</form>
					</div>

					<!-- Comments -->
					<div class="card p-4 sm:p-5">
						<h2 class="label">Discussion</h2>
						<ul class="space-y-4">
							<li v-for="c in task.comments" :key="c.name" class="group flex gap-3">
								<Avatar :name="c.by_name" size="sm" />
								<div class="min-w-0 flex-1">
									<p class="text-sm"><span class="font-medium">{{ c.by_name }}</span> <span class="text-xs text-slate-400">{{ formatDateTime(c.creation) }}</span></p>
									<div class="mt-0.5 break-words text-sm text-slate-700" v-html="c.content"></div>
								</div>
								<button v-if="c.can_delete" class="invisible self-start text-slate-400 hover:text-red-600 group-hover:visible" @click="deleteComment(c)"><Icon name="trash" cls="h-4 w-4" /></button>
							</li>
						</ul>
						<p v-if="!task.comments.length" class="text-sm text-slate-400">No comments yet. Ask a question or share an update.</p>
						<form class="mt-4" @submit.prevent="addComment">
							<textarea v-model="comment" rows="2" class="input" placeholder="Write a comment…" @keydown.ctrl.enter="addComment"></textarea>
							<div class="mt-2 flex justify-end"><button class="btn-primary" :disabled="!comment.trim() || busy">Comment</button></div>
						</form>
					</div>
				</div>

				<div class="space-y-4">
					<!-- Details -->
					<div class="card divide-y divide-slate-100 text-sm">
						<div class="flex items-center justify-between gap-2 p-3">
							<span class="text-slate-500">Assigned to</span>
							<span class="inline-flex items-center gap-1.5 font-medium"><Avatar :name="task.assigned_to_name" size="xs" />{{ task.assigned_to_name || task.assigned_to }}</span>
						</div>
						<div class="flex justify-between gap-2 p-3"><span class="text-slate-500">Assigned by</span><span>{{ task.assigned_by_name || "—" }}</span></div>
						<div class="flex justify-between gap-2 p-3"><span class="text-slate-500">Start</span><span>{{ formatDate(task.start_date) || "—" }}</span></div>
						<div class="flex justify-between gap-2 p-3"><span class="text-slate-500">Due</span><span>{{ formatDate(task.due_date) || "—" }}</span></div>
						<div v-if="task.completed_on" class="flex justify-between gap-2 p-3"><span class="text-slate-500">Completed</span><span>{{ formatDateTime(task.completed_on) }}</span></div>
					</div>

					<!-- Attachments -->
					<div class="card p-4">
						<div class="mb-2 flex items-center justify-between">
							<h2 class="label !mb-0">Attachments</h2>
							<label class="btn-ghost cursor-pointer px-2 py-1 text-xs">
								<Icon name="paperclip" cls="h-4 w-4" />{{ uploading ? "Uploading…" : "Add" }}
								<input type="file" class="hidden" multiple :disabled="uploading" @change="upload" />
							</label>
						</div>
						<ul class="space-y-1.5">
							<li v-for="f in task.attachments" :key="f.name" class="group flex items-center gap-2 text-sm">
								<Icon name="paperclip" cls="h-4 w-4 shrink-0 text-slate-400" />
								<a :href="f.file_url" target="_blank" rel="noopener" class="min-w-0 flex-1 truncate text-blue-600 hover:underline">{{ f.file_name }}</a>
								<button class="invisible text-slate-400 hover:text-red-600 group-hover:visible" @click="removeFile(f)"><Icon name="x" cls="h-4 w-4" /></button>
							</li>
						</ul>
						<p v-if="!task.attachments.length" class="text-sm text-slate-400">No files.</p>
					</div>

					<!-- Review history -->
					<div v-if="task.reviews.length" class="card p-4">
						<h2 class="label">Review history</h2>
						<ul class="space-y-3">
							<li v-for="r in task.reviews" :key="r.name" class="text-sm">
								<div class="flex items-center justify-between">
									<span :class="r.action === 'Approved' ? 'font-medium text-emerald-700' : 'font-medium text-orange-700'">{{ r.action }}</span>
									<Stars v-if="r.rating" :model-value="r.rating" readonly size="h-3.5 w-3.5" />
								</div>
								<p class="text-xs text-slate-500">{{ r.reviewer_name }} · {{ formatDateTime(r.reviewed_on) }}</p>
								<p v-if="r.remarks" class="mt-1 whitespace-pre-line text-slate-600">{{ r.remarks }}</p>
							</li>
						</ul>
					</div>
				</div>
			</div>
		</template>

		<!-- Review dialog -->
		<Modal :open="review.open" :title="review.action === 'approve' ? 'Approve task' : 'Request changes'" @close="review.open = false">
			<div class="space-y-4">
				<div v-if="review.action === 'approve'">
					<label class="label">How well was it done?</label>
					<Stars v-model="review.rating" size="h-9 w-9" />
					<p class="mt-1 text-xs text-slate-500">{{ ratingHint }}</p>
				</div>
				<div>
					<label class="label">{{ review.action === "approve" ? "Feedback (optional)" : "What needs to change? *" }}</label>
					<textarea v-model="review.remarks" rows="4" class="input" :placeholder="review.action === 'approve' ? 'Great work on…' : 'Please update…'"></textarea>
				</div>
			</div>
			<template #footer>
				<button class="btn-secondary" @click="review.open = false">Cancel</button>
				<button
					:class="review.action === 'approve' ? 'btn-success' : 'btn-primary'"
					:disabled="busy || (review.action === 'approve' ? !review.rating : !review.remarks.trim())"
					@click="submitReview"
				>{{ review.action === "approve" ? "Approve" : "Send back" }}</button>
			</template>
		</Modal>

		<TaskForm v-if="task" :open="formOpen" :task="task" @close="formOpen = false" @saved="(t) => (task = t)" />
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { call, uploadFile } from "../api";
import { refreshCounts, toast, toastError } from "../store";
import { dueLabel, formatDate, formatDateTime, STATUS_ACTION } from "../utils";
import Icon from "../components/Icon.vue";
import Avatar from "../components/Avatar.vue";
import Spinner from "../components/Spinner.vue";
import Empty from "../components/Empty.vue";
import Modal from "../components/Modal.vue";
import Stars from "../components/Stars.vue";
import StatusBadge from "../components/StatusBadge.vue";
import PriorityBadge from "../components/PriorityBadge.vue";
import TaskForm from "../components/TaskForm.vue";

const props = defineProps({ name: String });
const router = useRouter();
const task = ref(null);
const error = ref("");
const busy = ref(false);
const uploading = ref(false);
const formOpen = ref(false);
const newItem = ref("");
const comment = ref("");
const review = reactive({ open: false, action: "approve", rating: 0, remarks: "" });

const due = computed(() => dueLabel(task.value));
const doneCount = computed(() => task.value.checklist.filter((r) => r.is_done).length);
const primaryStatuses = computed(() => task.value.perms.statuses || []);
const lastReviewer = computed(() => task.value.reviews.find((r) => r.action === "Approved")?.reviewer_name || "head");
const ratingHint = computed(() => ["Tap a star", "Poor", "Needs improvement", "Good", "Very good", "Excellent"][review.rating || 0]);

function goBack() {
	if (window.history.state?.back) router.back();
	else router.push("/my");
}

async function load() {
	try {
		task.value = await call("tasks.get_task", { name: props.name });
	} catch (e) {
		error.value = e.message;
	}
}

async function run(method, args, msg) {
	busy.value = true;
	try {
		task.value = await call(method, { name: props.name, ...args });
		if (msg) toast(msg);
		return true;
	} catch (e) {
		toastError(e);
		return false;
	} finally {
		busy.value = false;
	}
}

async function setStatus(status) {
	if (status === "Cancelled" && !confirm("Cancel this task?")) return;
	const labels = { "Submitted for Review": "Submitted for review", Completed: "Task completed 🎉", "In Progress": "Started", Open: "Reopened", Cancelled: "Task cancelled" };
	if (await run("tasks.set_status", { status }, labels[status])) refreshCounts();
}

function openReview(action) {
	Object.assign(review, { open: true, action, rating: action === "approve" ? 4 : 0, remarks: "" });
}
async function submitReview() {
	const ok = await run("review.review_task", { action: review.action, rating: review.rating, remarks: review.remarks }, review.action === "approve" ? "Approved" : "Sent back for changes");
	if (ok) {
		review.open = false;
		refreshCounts();
	}
}

async function toggleItem(row, checked) {
	await run("tasks.toggle_checklist_item", { row: row.name, is_done: checked ? 1 : 0 });
}
async function addItem() {
	if (await run("tasks.add_checklist_item", { item: newItem.value })) newItem.value = "";
}
async function deleteItem(row) {
	await run("tasks.delete_checklist_item", { row: row.name });
}
async function addComment() {
	if (!comment.value.trim()) return;
	if (await run("tasks.add_comment", { content: comment.value })) comment.value = "";
}
async function deleteComment(c) {
	if (confirm("Delete this comment?")) await run("tasks.delete_comment", { comment: c.name });
}

async function upload(e) {
	const files = [...e.target.files];
	e.target.value = "";
	if (!files.length) return;
	uploading.value = true;
	try {
		for (const f of files) {
			if (f.size > 25 * 1024 * 1024) {
				toast(`${f.name} is larger than 25 MB`, "error");
				continue;
			}
			await uploadFile(f, "TM Task", props.name);
		}
		toast("Uploaded");
		await load();
	} catch (err) {
		toastError(err);
	} finally {
		uploading.value = false;
	}
}
async function removeFile(f) {
	if (confirm(`Remove ${f.file_name}?`)) await run("tasks.remove_attachment", { file: f.name }, "File removed");
}

async function remove() {
	if (!confirm("Delete this task permanently? This cannot be undone.")) return;
	try {
		await call("tasks.delete_task", { name: props.name });
		toast("Task deleted");
		refreshCounts();
		router.push("/my");
	} catch (e) {
		toastError(e);
	}
}

onMounted(load);
</script>

<template>
	<div v-if="noAccess" class="flex min-h-screen items-center justify-center p-6">
		<div class="card max-w-md p-8 text-center">
			<img :src="logo" class="mx-auto mb-4 h-12 w-12" alt="" />
			<h1 class="text-lg font-semibold">No department access yet</h1>
			<p class="mt-2 text-sm text-slate-500">
				Your account is not part of any department in the task system. Please ask your department head to add you.
			</p>
			<button class="btn-secondary mt-6" @click="logout">Log out</button>
		</div>
	</div>

	<div v-else-if="!store.ready" class="flex min-h-screen items-center justify-center">
		<Spinner v-if="!bootError" />
		<div v-else class="card max-w-md p-6 text-center">
			<p class="font-medium text-red-600">{{ bootError }}</p>
			<button class="btn-primary mt-4" @click="init">Try again</button>
		</div>
	</div>

	<div v-else class="min-h-screen lg:flex">
		<!-- Sidebar (desktop) -->
		<aside class="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-slate-200 bg-white lg:flex">
			<div class="flex items-center gap-2.5 px-5 py-5">
				<img :src="logo" class="h-8 w-8" alt="" />
				<span class="font-semibold text-slate-900">{{ store.boot.settings.portal_title }}</span>
			</div>
			<nav class="flex-1 space-y-0.5 overflow-y-auto px-3">
				<template v-for="item in nav" :key="item.to">
					<p v-if="item.section" class="px-3 pb-1 pt-4 text-[11px] font-semibold uppercase tracking-wider text-slate-400">{{ item.section }}</p>
					<router-link
						:to="item.to"
						class="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100"
						active-class="!bg-blue-50 !text-blue-700"
					>
						<Icon :name="item.icon" cls="h-[18px] w-[18px]" />
						<span class="flex-1">{{ item.label }}</span>
						<span v-if="item.badge" :class="['rounded-full px-1.5 text-xs font-semibold', item.badgeTone || 'bg-slate-200 text-slate-700']">{{ item.badge }}</span>
					</router-link>
				</template>
			</nav>
			<div class="border-t border-slate-200 p-3">
				<div class="flex items-center gap-2.5 rounded-lg px-2 py-2">
					<Avatar :name="store.boot.full_name" :image="store.boot.user_image" size="md" />
					<div class="min-w-0 flex-1">
						<p class="truncate text-sm font-medium">{{ store.boot.full_name }}</p>
						<p class="truncate text-xs text-slate-500">{{ roleLabel }}</p>
					</div>
					<a v-if="store.boot.is_system_user" href="/app" class="btn-ghost p-1.5" title="Open ERP desk"><Icon name="external" cls="h-4 w-4" /></a>
					<button class="btn-ghost p-1.5" title="Log out" @click="logout"><Icon name="logout" cls="h-4 w-4" /></button>
				</div>
			</div>
		</aside>

		<!-- Mobile header -->
		<header class="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur lg:hidden">
			<div class="flex items-center gap-2">
				<img :src="logo" class="h-7 w-7" alt="" />
				<span class="font-semibold">{{ store.boot.settings.portal_title }}</span>
			</div>
			<button class="btn-ghost p-1.5" aria-label="Menu" @click="menuOpen = true"><Icon name="menu" /></button>
		</header>

		<main class="min-w-0 flex-1 pb-24 lg:pb-8">
			<router-view v-slot="{ Component }">
				<component :is="Component" :key="$route.fullPath" />
			</router-view>
		</main>

		<!-- Mobile bottom nav -->
		<nav class="fixed inset-x-0 bottom-0 z-30 flex border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)] lg:hidden">
			<router-link
				v-for="item in mobileNav"
				:key="item.to"
				:to="item.to"
				class="relative flex flex-1 flex-col items-center gap-0.5 py-2 text-[11px] font-medium text-slate-500"
				active-class="!text-blue-600"
			>
				<Icon :name="item.icon" />
				{{ item.short || item.label }}
				<span v-if="item.badge" class="absolute right-1/2 top-1 translate-x-4 rounded-full bg-red-500 px-1 text-[10px] text-white">{{ item.badge }}</span>
			</router-link>
		</nav>

		<!-- Mobile menu drawer -->
		<div v-if="menuOpen" class="fixed inset-0 z-40 bg-slate-900/40 lg:hidden" @click.self="menuOpen = false">
			<div class="absolute right-0 top-0 flex h-full w-72 flex-col bg-white shadow-xl">
				<div class="flex items-center gap-3 border-b border-slate-100 p-4">
					<Avatar :name="store.boot.full_name" :image="store.boot.user_image" size="md" />
					<div class="min-w-0 flex-1">
						<p class="truncate font-medium">{{ store.boot.full_name }}</p>
						<p class="truncate text-xs text-slate-500">{{ roleLabel }}</p>
					</div>
				</div>
				<nav class="flex-1 space-y-0.5 overflow-y-auto p-3" @click="menuOpen = false">
					<router-link v-for="item in nav" :key="item.to" :to="item.to" class="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-100" active-class="!bg-blue-50 !text-blue-700">
						<Icon :name="item.icon" cls="h-[18px] w-[18px]" />{{ item.label }}
					</router-link>
				</nav>
				<div class="space-y-1 border-t border-slate-100 p-3">
					<a v-if="store.boot.is_system_user" href="/app" class="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-700 hover:bg-slate-100"><Icon name="external" cls="h-[18px] w-[18px]" />ERP desk</a>
					<button class="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-red-600 hover:bg-red-50" @click="logout"><Icon name="logout" cls="h-[18px] w-[18px]" />Log out</button>
				</div>
			</div>
		</div>
	</div>

	<!-- Toasts -->
	<div class="pointer-events-none fixed inset-x-0 bottom-20 z-[60] flex flex-col items-center gap-2 px-4 lg:bottom-6">
		<div
			v-for="t in store.toasts"
			:key="t.id"
			:class="['pointer-events-auto max-w-md whitespace-pre-line rounded-lg px-4 py-2.5 text-sm font-medium text-white shadow-lg', t.type === 'error' ? 'bg-red-600' : 'bg-slate-900']"
		>{{ t.message }}</div>
	</div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { logout } from "./api";
import { loadBoot, refreshCounts, store } from "./store";
import Icon from "./components/Icon.vue";
import Avatar from "./components/Avatar.vue";
import Spinner from "./components/Spinner.vue";

const router = useRouter();
const logo = "/assets/sibbc_tasks/images/logo.svg";
const noAccess = window.tm_no_access === "1";
const bootError = ref("");
const menuOpen = ref(false);

async function init() {
	bootError.value = "";
	try {
		await loadBoot();
	} catch (e) {
		bootError.value = e.message;
	}
}

const isHead = computed(() => store.boot?.is_admin || store.boot?.is_head);
const roleLabel = computed(() => (store.boot?.is_admin ? "Task Admin" : store.boot?.is_head ? "Department Head" : "Team Member"));

const nav = computed(() => {
	const c = store.counts || {};
	const items = [
		{ to: "/my", label: "My Tasks", short: "My Tasks", icon: "check-square", badge: c.overdue || null, badgeTone: "bg-red-100 text-red-700" },
	];
	if (isHead.value) {
		items.push(
			{ to: "/board", label: "Department Board", short: "Board", icon: "board", section: "Department" },
			{ to: "/reviews", label: "Review Queue", short: "Reviews", icon: "star", badge: c.to_review || null, badgeTone: "bg-amber-100 text-amber-800" },
			{ to: "/team", label: "Team", icon: "users" },
			{ to: "/dashboard", label: "Dashboard", short: "Stats", icon: "chart" }
		);
	}
	items.push({ to: "/performance", label: "Performance Reviews", short: "Reviews", icon: "award", section: isHead.value ? "People" : undefined });
	if (store.boot?.is_admin) items.push({ to: "/departments", label: "Departments", icon: "building", section: "Admin" });
	return items;
});

const mobileNav = computed(() => {
	const pick = isHead.value ? ["/my", "/board", "/reviews", "/dashboard"] : ["/my", "/performance"];
	return nav.value.filter((n) => pick.includes(n.to));
});

let timer;
function onFocus() {
	if (store.ready) refreshCounts();
}
onMounted(() => {
	if (!noAccess) init();
	window.addEventListener("focus", onFocus);
	timer = setInterval(onFocus, 120000);
});
onBeforeUnmount(() => {
	window.removeEventListener("focus", onFocus);
	clearInterval(timer);
});
router.afterEach(() => (menuOpen.value = false));
</script>

import { createRouter, createWebHistory } from "vue-router";

const routes = [
	{ path: "/", redirect: "/my" },
	{ path: "/my", name: "my", component: () => import("./pages/MyTasks.vue") },
	{ path: "/task/:name", name: "task", component: () => import("./pages/TaskDetail.vue"), props: true },
	{ path: "/board/:dept?", name: "board", component: () => import("./pages/Board.vue"), meta: { head: true } },
	{ path: "/team/:dept?", name: "team", component: () => import("./pages/Team.vue"), meta: { head: true } },
	{ path: "/reviews", name: "reviews", component: () => import("./pages/ReviewQueue.vue"), meta: { head: true } },
	{ path: "/dashboard/:dept?", name: "dashboard", component: () => import("./pages/Dashboard.vue"), meta: { head: true } },
	{ path: "/performance", name: "performance", component: () => import("./pages/Performance.vue") },
	{ path: "/performance/new", name: "performance-new", component: () => import("./pages/PerformanceForm.vue") },
	{ path: "/performance/:name", name: "performance-view", component: () => import("./pages/PerformanceForm.vue"), props: true },
	{ path: "/departments", name: "departments", component: () => import("./pages/Departments.vue"), meta: { admin: true } },
	{ path: "/:pathMatch(.*)*", redirect: "/my" },
];

export default createRouter({
	history: createWebHistory("/tasks"),
	routes,
	scrollBehavior: () => ({ top: 0 }),
});

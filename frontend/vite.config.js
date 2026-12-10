import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import path from "node:path";

// For local development point this at a running Frappe site, e.g.
//   VITE_FRAPPE_URL=http://localhost:8000 npm run dev
const target = process.env.VITE_FRAPPE_URL || "http://localhost:8000";

export default defineConfig(({ command }) => ({
	plugins: [vue()],
	base: command === "build" ? "/assets/sibbc_tasks/frontend/" : "/",
	resolve: { alias: { "@": path.resolve(__dirname, "src") } },
	build: {
		outDir: "../sibbc_tasks/public/frontend",
		emptyOutDir: true,
		target: "es2018",
	},
	server: {
		port: 8080,
		proxy: {
			"^/(api|assets|files|private|login|app)": { target, changeOrigin: true },
		},
	},
}));

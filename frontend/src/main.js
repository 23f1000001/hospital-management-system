import { createApp } from "vue";

import App from "./App.vue";
import router from "./router";
import "./assets/ui.css";

const originalFetch = window.fetch.bind(window);
const loopbackHosts = new Set(["localhost", "127.0.0.1"]);

function normalizeBackendUrl(rawUrl) {
	try {
		const parsed = new URL(rawUrl, window.location.origin);
		const isBackendPort = parsed.port === "5000";
		const isLoopbackHost = loopbackHosts.has(parsed.hostname);
		if (!isBackendPort || !isLoopbackHost) {
			return rawUrl;
		}

		const currentHost = window.location.hostname;
		if (!loopbackHosts.has(currentHost)) {
			return rawUrl;
		}

		parsed.hostname = currentHost;
		return parsed.toString();
	} catch {
		return rawUrl;
	}
}

window.fetch = (input, init = {}) => {
	const originalUrl = typeof input === "string" ? input : input?.url || "";
	const normalizedUrl = normalizeBackendUrl(originalUrl);
	const url = normalizedUrl;
	const isBackendRequest =
		url.startsWith("http://127.0.0.1:5000") ||
		url.startsWith("http://localhost:5000") ||
		url.startsWith("/api/") ||
		url.startsWith("/auth/");

	if (!isBackendRequest) {
		return originalFetch(input, init);
	}

	const nextInput = typeof input === "string" ? normalizedUrl : input;

	return originalFetch(nextInput, {
		...init,
		credentials: init.credentials || "include",
	});
};

const app = createApp(App);

app.use(router);

app.mount("#app");

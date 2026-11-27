<template>
	<main ref="scroller" class="min-h-0 flex-1 overflow-y-auto" @scroll.passive="remember">
		<div class="page-frame">
			<div
				ref="content"
				class="page-col flex flex-col gap-4 pb-10 pt-2"
				:class="widths[width]"
			>
				<header v-if="title" class="flex items-end gap-3">
					<div class="flex min-w-0 flex-1 flex-col gap-1">
						<button
							v-if="back"
							type="button"
							class="tap -ml-1 flex items-center gap-1 self-start rounded-control px-1 py-0.5 text-sm text-ink-gray-6 hover:text-ink-gray-9"
							@click="goBack"
						>
							<LucideChevronLeft class="size-4" /> {{ back }}
						</button>
						<p
							v-if="overline"
							class="text-xs font-semibold uppercase tracking-[0.08em] text-ink-gray-5"
						>
							{{ overline }}
						</p>
						<h1
							class="text-display font-semibold leading-tight tracking-tight text-ink-gray-9 [text-wrap:balance]"
						>
							{{ title }}
						</h1>
						<p v-if="subtitle" class="text-base text-ink-gray-6">{{ subtitle }}</p>
					</div>
					<div class="flex shrink-0 items-center gap-2">
						<slot name="actions" />
						<router-link
							v-if="create"
							:to="create.to"
							:aria-label="create.label"
							:title="create.label"
							class="grid size-10 shrink-0 place-items-center rounded-field bg-brand text-white transition-transform hover:bg-surface-gray-9 active:scale-95"
						>
							<LucidePlus class="size-5" />
						</router-link>
					</div>
				</header>
				<slot />
			</div>
		</div>
	</main>
</template>

<script>
const positions = new Map();
</script>

<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

const props = defineProps({
	title: { type: String, default: "" },
	subtitle: { type: String, default: "" },
	overline: { type: String, default: "" },
	// The page's own ＋: { to, label }, e.g. a new lead on Pipeline.
	create: { type: Object, default: null },
	back: { type: String, default: "" },
	backTo: { type: Object, default: null },
	width: { type: String, default: "md" },
});
const widths = { sm: "page-col-sm", md: "page-col-md", lg: "" };
const router = useRouter();
const route = useRoute();

// Back returns to where the list was: each page remembers how far it was scrolled (by its URL), and
// goes back there once its rows have loaded and the page is tall enough again.
const scroller = ref(null);
const content = ref(null);
const saved = positions.get(route.fullPath) || 0;
let observer = null;

function remember() {
	positions.set(route.fullPath, scroller.value?.scrollTop || 0);
}
function restore() {
	const box = scroller.value;
	if (!box || box.scrollHeight - box.clientHeight < saved) return;
	box.scrollTop = saved;
	observer?.disconnect();
}
onMounted(() => {
	if (!saved || !window.history.state?.forward) return;
	observer = new ResizeObserver(restore);
	observer.observe(content.value);
	setTimeout(() => observer?.disconnect(), 3000);
});
onBeforeUnmount(() => observer?.disconnect());

function goBack() {
	if (window.history.state?.back) router.back();
	else router.push(props.backTo || { name: "Today" });
}
</script>

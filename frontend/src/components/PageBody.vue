<template>
	<main ref="scroller" class="min-h-0 flex-1 overflow-y-auto" @scroll.passive="remember">
		<!-- a main page's title and actions sit in the top bar (AppHeader), as on WhatsApp's tabs -->
		<Teleport v-if="inBar" to="#page-title" defer>
			<div class="flex min-w-0 flex-1 flex-col">
				<h1 class="truncate text-lg font-bold leading-tight tracking-tight text-title">
					{{ title }}
				</h1>
				<p v-if="barLine" class="truncate text-xs leading-snug text-ink-gray-6">
					{{ barLine }}
				</p>
			</div>
			<div v-if="$slots.actions || create" class="flex shrink-0 items-center gap-1">
				<slot name="actions" />
				<router-link
					v-if="create"
					:to="create.to"
					:aria-label="create.label"
					:title="create.label"
					class="flex h-9 shrink-0 items-center justify-center gap-1.5 rounded-pill bg-brand text-sm font-semibold text-white transition-transform hover:bg-surface-gray-9 active:scale-95 max-md:w-9 md:pl-3 md:pr-4"
				>
					<LucidePlus class="size-5 md:size-4" />
					<span class="max-md:hidden">{{ create.label }}</span>
				</router-link>
			</div>
		</Teleport>
		<HeroBand v-if="hero && $slots.hero && !isDesktop" :column="widths[width]">
			<slot name="hero" />
		</HeroBand>
		<div
			class="page-frame"
			:class="[
				hero && $slots.hero ? 'pt-4' : (hero || isDesktop) && 'pt-3',
				width === 'full' && 'page-frame-full',
			]"
		>
			<div
				ref="content"
				class="page-col flex flex-col gap-4 pb-10"
				:class="[widths[width], !hero && 'pt-2']"
			>
				<PageHeader
					v-if="title && !inBar"
					:title="title"
					:subtitle="subtitle"
					:overline="overline"
					:plain-overline="plainOverline"
					:create="create"
					:back="back"
					@back="goBack"
				>
					<template v-if="$slots.badge" #badge><slot name="badge" /></template>
					<template v-if="$slots.tools && isDesktop" #tools
						><slot name="tools"
					/></template>
					<template v-if="$slots.actions" #actions><slot name="actions" /></template>
				</PageHeader>
				<!-- a page with its own heading (a deal, a customer) -->
				<BackButton v-else-if="back && !title" :label="back" @click="goBack" />
				<!-- a list's search and views: beside the title on a laptop, else in a row of their own -->
				<div v-if="$slots.tools && !isDesktop" class="flex items-center gap-2">
					<slot name="tools" />
				</div>
				<slot v-if="hero && isDesktop" name="hero" />
				<slot />
			</div>
		</div>
	</main>
</template>

<script>
const positions = new Map();
</script>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import BackButton from "@/components/BackButton.vue";
import HeroBand from "@/components/HeroBand.vue";
import PageHeader from "@/components/PageHeader.vue";
import { isDesktop } from "@/desktop";
import { ui } from "@/ui";
import { goBack as goBackTo } from "@/utils/back";

const props = defineProps({
	title: { type: String, default: "" },
	subtitle: { type: String, default: "" },
	overline: { type: String, default: "" },
	plainOverline: { type: Boolean, default: false },
	// The page's own ＋: { to, label }, e.g. a new lead on Pipeline.
	create: { type: Object, default: null },
	back: { type: String, default: "" },
	backTo: { type: Object, default: null },
	width: { type: String, default: "md" },
	// a main page: its title (and its #hero slot, e.g. figures) at the head of the page (HeroBand)
	hero: { type: Boolean, default: false },
});
const widths = { sm: "page-col-sm", md: "page-col-md", lg: "", full: "" };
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

// a main page with a title shows it in the top bar, in place of the brand; a laptop's top bar has the
// sections, so the title heads the page
const inBar = computed(() => props.hero && Boolean(props.title) && !isDesktop.value);
const barLine = computed(() => [props.overline, props.subtitle].filter(Boolean).join(" · "));
const counted = ref(false);
function countTitle(shown) {
	if (shown === counted.value) return;
	counted.value = shown;
	ui.barTitles += shown ? 1 : -1;
}
onMounted(() => watch(inBar, countTitle, { immediate: true }));
onBeforeUnmount(() => countTitle(false));

function goBack() {
	goBackTo(router, props.backTo || { name: "Today" });
}
</script>

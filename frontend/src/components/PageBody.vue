<template>
	<main ref="scroller" class="min-h-0 flex-1 overflow-y-auto" @scroll.passive="remember">
		<HeroBand v-if="hero" :column="widths[width]">
			<PageHeader
				v-if="title"
				:title="title"
				:subtitle="subtitle"
				:overline="overline"
				:plain-overline="plainOverline"
				:create="create"
				:back="back"
				hero
				@back="goBack"
			>
				<template v-if="$slots.actions" #actions><slot name="actions" /></template>
			</PageHeader>
			<slot name="hero" />
		</HeroBand>
		<div class="page-frame" :class="hero && 'pt-4'">
			<div
				ref="content"
				class="page-col flex flex-col gap-4 pb-10"
				:class="[widths[width], !hero && 'pt-2']"
			>
				<PageHeader
					v-if="title && !hero"
					:title="title"
					:subtitle="subtitle"
					:overline="overline"
					:plain-overline="plainOverline"
					:create="create"
					:back="back"
					@back="goBack"
				>
					<template v-if="$slots.actions" #actions><slot name="actions" /></template>
				</PageHeader>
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
import HeroBand from "@/components/HeroBand.vue";
import PageHeader from "@/components/PageHeader.vue";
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
	goBackTo(router, props.backTo || { name: "Today" });
}
</script>

<template>
	<div class="flex flex-col gap-3">
		<div class="flex items-center gap-2">
			<button
				type="button"
				class="tap grid size-9 shrink-0 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
				aria-label="Back"
				@click="back"
			>
				<LucideArrowLeft class="size-4" />
			</button>
			<p class="min-w-0 flex-1 truncate text-base font-semibold text-ink-gray-9">
				{{ way.length ? way.map((step) => step.label).join(" › ") : "Pick a field" }}
			</p>
		</div>
		<input
			v-model="text"
			type="search"
			class="field"
			placeholder="Search fields"
			aria-label="Search fields"
			autocomplete="off"
		/>
		<p v-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
		<p v-else-if="loading" class="py-4 text-base text-ink-gray-6">Loading…</p>
		<ul v-else class="flex flex-col">
			<li
				v-for="field in shown"
				:key="field.value"
				class="flex items-stretch border-t border-outline-gray-1 first:border-t-0"
			>
				<button
					type="button"
					class="min-w-0 flex-1 truncate px-2 py-2.5 text-left text-base text-ink-gray-9 hover:bg-surface-gray-1"
					@click="field.kind ? emit('pick', field) : enter(field)"
				>
					{{ field.label }}
					<span v-if="field.opens === 'lines'" class="text-ink-gray-5">· lines</span>
				</button>
				<button
					v-if="field.opens"
					type="button"
					class="flex shrink-0 items-center gap-1 px-2 text-sm text-ink-gray-6 hover:bg-surface-gray-1 hover:text-ink-gray-9"
					:aria-label="`Fields of ${field.label}`"
					@click="enter(field)"
				>
					Its fields <LucideChevronRight class="size-4" />
				</button>
			</li>
			<li v-if="!shown.length" class="py-4 text-base text-ink-gray-6">No field matches.</li>
		</ul>
	</div>
</template>

<script setup>
// Any field of a report's records, or of what they link to: a link and a table of lines open their own.
import { computed, ref, watch } from "vue";
import { errorText, get } from "@/utils/api";

const props = defineProps({ doctype: { type: String, required: true } });
const emit = defineEmits(["pick", "close"]);

const way = ref([]);
const text = ref("");
const fields = ref([]);
const loading = ref(false);
const error = ref("");

const shown = computed(() => {
	const words = text.value.toLowerCase().split(/\s+/).filter(Boolean);
	return fields.value.filter((field) => {
		const name = `${field.label} ${field.value}`.toLowerCase();
		return words.every((word) => name.includes(word));
	});
});

let latest = 0;
async function load() {
	const ticket = ++latest;
	loading.value = true;
	error.value = "";
	try {
		const found = await get("sales_one.api.reports.get_fields", {
			doctype: props.doctype,
			path: way.value.at(-1)?.value || "",
		});
		if (ticket === latest) fields.value = found;
	} catch (e) {
		if (ticket === latest) error.value = errorText(e, "The fields couldn't be loaded.");
	} finally {
		if (ticket === latest) loading.value = false;
	}
}
function enter(field) {
	text.value = "";
	way.value = [...way.value, field];
}
function back() {
	text.value = "";
	if (way.value.length) way.value = way.value.slice(0, -1);
	else emit("close");
}
watch(way, load, { immediate: true });
</script>

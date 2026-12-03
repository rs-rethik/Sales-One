<template>
	<button
		v-bind="$attrs"
		:id="id"
		type="button"
		class="field flex items-center gap-2 text-left"
		aria-haspopup="listbox"
		:aria-expanded="open"
		:aria-label="label ? `${label}: ${chosen?.label || placeholder}` : undefined"
		@click="open = true"
	>
		<span
			class="min-w-0 flex-1 truncate"
			:class="chosen ? 'text-ink-gray-9' : 'text-ink-gray-5'"
		>
			{{ chosen ? chosen.short || chosen.label : placeholder }}
		</span>
		<LucideChevronDown class="size-4 shrink-0 text-ink-gray-5" aria-hidden="true" />
	</button>

	<BottomSheet v-model="open" :title="label || placeholder">
		<!-- a long list (states, countries, industries): type to find one -->
		<div v-if="searchable" class="sticky top-0 z-10 bg-surface-base px-5 pb-2">
			<div class="relative">
				<LucideSearch
					class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-gray-5"
				/>
				<input
					ref="search"
					v-model="text"
					type="text"
					enterkeyhint="search"
					autocomplete="off"
					class="field"
					style="padding-left: 2.25rem"
					:placeholder="`Search ${(label || 'the list').toLowerCase()}`"
					@keydown.enter.prevent="onEnter"
				/>
			</div>
		</div>
		<ul role="listbox" :aria-label="label || placeholder" class="flex flex-col px-2 pb-3">
			<li v-for="option in shown" :key="option.value">
				<button
					:ref="(el) => option.value === model && (selectedRow = el)"
					type="button"
					role="option"
					:aria-selected="option.value === model"
					class="flex min-h-11 w-full items-center gap-3 rounded-field px-3 py-2 text-left text-base hover:bg-surface-gray-1 active:bg-surface-gray-2"
					:class="
						option.value === model ? 'font-semibold text-brand-ink' : 'text-ink-gray-9'
					"
					@click="pick(option.value)"
				>
					<span class="min-w-0 flex-1">{{ option.label }}</span>
					<LucideCheck
						v-if="option.value === model"
						class="size-5 shrink-0"
						aria-hidden="true"
					/>
				</button>
			</li>
			<!-- allowCustom: a name the list doesn't have (a town that isn't a district) -->
			<li v-if="typedNew">
				<button
					type="button"
					class="flex min-h-11 w-full items-center gap-3 rounded-field px-3 py-2 text-left text-base text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
					@click="pick(typedNew)"
				>
					<LucidePlus class="size-5 shrink-0" aria-hidden="true" />
					<span class="min-w-0 flex-1">Use “{{ typedNew }}”</span>
				</button>
			</li>
			<li
				v-if="!shown.length && !typedNew"
				class="px-3 py-6 text-center text-base text-ink-gray-6"
			>
				{{
					allowCustom && !text.trim()
						? "Type the name above."
						: `Nothing matches “${text}”.`
				}}
			</li>
		</ul>
	</BottomSheet>
</template>

<script setup>
// A dropdown in the app's own look. The box is a field; tapping it opens a sheet (a panel on a
// laptop) with the choices as rows and a tick on the chosen one, so a long choice wraps instead of
// running off the screen as the browser's own select list did. A list longer than 8 can be searched.
// options: strings, or { value, label, short } (short: what the box shows, e.g. "+91").
// allowCustom: the search can also take a name the list doesn't have (a city).
import { computed, nextTick, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";

// two roots (the box and its sheet): a class given to it goes on the box
defineOptions({ inheritAttrs: false });

const model = defineModel({ type: String, default: "" });
const props = defineProps({
	options: { type: Array, required: true },
	id: { type: String, default: undefined },
	// the sheet's title, e.g. "Source"
	label: { type: String, default: "" },
	placeholder: { type: String, default: "Pick one" },
	// "" is a choice of its own (e.g. "Not known"): listed first with the placeholder as its name
	allowEmpty: { type: Boolean, default: false },
	// a name typed in the search can be used even when the list doesn't have it
	allowCustom: { type: Boolean, default: false },
});

const open = ref(false);
const text = ref("");
const search = ref(null);
const selectedRow = ref(null);

const list = computed(() => {
	const rows = props.options.map((o) =>
		typeof o === "string" ? { value: o, label: o } : { ...o, label: o.label ?? o.value }
	);
	return props.allowEmpty ? [{ value: "", label: props.placeholder }, ...rows] : rows;
});
const chosen = computed(() => {
	if (model.value === "" && !props.allowEmpty) return null;
	const found = list.value.find((o) => o.value === model.value);
	return (
		found ||
		(props.allowCustom && model.value ? { value: model.value, label: model.value } : null)
	);
});
const searchable = computed(() => props.allowCustom || list.value.length > 8);
const shown = computed(() => {
	const words = text.value.trim().toLowerCase();
	return words ? list.value.filter((o) => o.label.toLowerCase().includes(words)) : list.value;
});

// the typed name, when the list has no row of exactly that name
const typedNew = computed(() => {
	const typed = text.value.trim();
	if (!props.allowCustom || !typed) return "";
	return list.value.some((o) => o.label.toLowerCase() === typed.toLowerCase()) ? "" : typed;
});

function onEnter() {
	if (shown.value.length === 1) pick(shown.value[0].value);
	else if (typedNew.value) pick(typedNew.value);
}

function pick(value) {
	model.value = value;
	open.value = false;
}

watch(open, async (value) => {
	if (!value) return;
	text.value = "";
	selectedRow.value = null;
	await nextTick();
	selectedRow.value?.scrollIntoView({ block: "center" });
	// a laptop starts typing at once, and so does an empty list (nothing to tap); a phone with a
	// list keeps its keyboard down until the search is tapped
	if (searchable.value && (matchMedia("(pointer: fine)").matches || !list.value.length))
		search.value?.focus();
});
</script>

<template>
	<div @keydown="onKey">
		<!-- a long list (states, countries, industries): type to find one -->
		<div
			v-if="searchable"
			class="sticky top-0 z-10 bg-surface-base"
			:class="compact ? 'p-2' : 'px-5 pb-2'"
		>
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
					@keydown.enter.prevent.stop="onEnter"
				/>
			</div>
		</div>
		<ul
			ref="box"
			role="listbox"
			:aria-label="label || 'Choices'"
			class="flex flex-col"
			:class="compact ? (searchable ? 'px-1.5 pb-1.5' : 'p-1.5') : 'px-2 pb-3'"
		>
			<li v-for="option in shown" :key="option.value">
				<button
					type="button"
					role="option"
					:aria-selected="option.value === value"
					:class="[
						ROW,
						size,
						option.value === value
							? 'font-semibold text-brand-ink'
							: 'text-ink-gray-9',
					]"
					@click="emit('pick', option.value)"
				>
					<span class="min-w-0 flex-1">{{ option.label }}</span>
					<LucideCheck
						v-if="option.value === value"
						class="shrink-0"
						:class="compact ? 'size-4' : 'size-5'"
						aria-hidden="true"
					/>
				</button>
			</li>
			<!-- allowCustom: a name the list doesn't have (a town that isn't a district) -->
			<li v-if="typedNew">
				<button
					type="button"
					:class="[ROW, size, 'text-brand-ink']"
					@click="emit('pick', typedNew)"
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
	</div>
</template>

<script setup>
// A dropdown's choices with their search (SelectField.vue): in a sheet on a phone or tablet, and
// compact, under the field, on a laptop. The arrow keys move between the choices.
import { computed, onMounted, ref } from "vue";

const props = defineProps({
	// { value, label }
	list: { type: Array, required: true },
	value: { type: String, default: "" },
	label: { type: String, default: "" },
	allowCustom: { type: Boolean, default: false },
	compact: { type: Boolean, default: false },
});
const emit = defineEmits(["pick"]);

const ROW =
	"flex w-full items-center gap-3 rounded-field text-left outline-none hover:bg-surface-gray-1 focus-visible:bg-surface-gray-2 active:bg-surface-gray-2";
const size = computed(() =>
	props.compact ? "min-h-9 px-2.5 py-1.5 text-sm" : "min-h-11 px-3 py-2 text-base"
);
const text = ref("");
const search = ref(null);
const box = ref(null);

const searchable = computed(() => props.allowCustom || props.list.length > 8);
const shown = computed(() => {
	const words = text.value.trim().toLowerCase();
	return words ? props.list.filter((o) => o.label.toLowerCase().includes(words)) : props.list;
});

// the typed name, when the list has no row of exactly that name
const typedNew = computed(() => {
	const typed = text.value.trim();
	if (!props.allowCustom || !typed) return "";
	return props.list.some((o) => o.label.toLowerCase() === typed.toLowerCase()) ? "" : typed;
});

function onEnter() {
	if (shown.value.length === 1) emit("pick", shown.value[0].value);
	else if (typedNew.value) emit("pick", typedNew.value);
}

const rows = () => [...box.value.querySelectorAll("button")];
function onKey(event) {
	const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
	if (!step) return;
	event.preventDefault();
	const all = rows();
	const next = all.indexOf(document.activeElement) + step;
	if (next < 0) search.value?.focus();
	else all[Math.min(next, all.length - 1)]?.focus();
}

onMounted(() => {
	const chosen = box.value.querySelector("[aria-selected=true]");
	chosen?.scrollIntoView({ block: props.compact ? "nearest" : "center" });
	// a laptop starts typing at once, and so does an empty list (nothing to tap); a phone with a
	// list keeps its keyboard down until the search is tapped
	const typing = matchMedia("(pointer: fine)").matches || !props.list.length;
	if (searchable.value && typing) search.value?.focus({ preventScroll: true });
	else if (props.compact) (chosen || rows()[0])?.focus({ preventScroll: true });
});
</script>

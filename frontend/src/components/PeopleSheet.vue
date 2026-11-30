<template>
	<BottomSheet v-model="open" :title="`Who works on this ${kind}`">
		<div class="flex max-h-[70vh] flex-col gap-3 px-5 pb-5 pt-1">
			<input
				v-if="(team || []).length > 8"
				v-model="query"
				type="search"
				class="field"
				placeholder="Find a person"
				aria-label="Find a person"
			/>
			<p v-if="team === null" class="py-4 text-base text-ink-gray-6" aria-busy="true">
				Loading your team…
			</p>
			<p v-else-if="!team.length" class="py-4 text-base text-ink-gray-6">
				Nobody to assign yet: your team has no Sales One users.
			</p>

			<ul v-else class="-mx-2 flex flex-col overflow-y-auto">
				<li
					v-for="person in shown"
					:key="person.name"
					class="flex min-h-12 items-center gap-3 rounded-field px-2 py-2"
					:class="!person.locked && 'hover:bg-surface-gray-1'"
				>
					<button
						type="button"
						class="flex min-w-0 flex-1 items-center gap-3 text-left disabled:cursor-default"
						:disabled="person.locked || person.name === owner"
						:aria-pressed="picked.has(person.name)"
						@click="toggle(person.name)"
					>
						<!-- the check lane stays when a row is not picked, so the names line up -->
						<span
							class="grid size-5 shrink-0 place-items-center rounded-[6px] border"
							:class="
								picked.has(person.name)
									? 'border-brand bg-brand text-white'
									: 'border-outline-gray-3'
							"
						>
							<LucideCheck v-if="picked.has(person.name)" class="size-3.5" />
						</span>
						<InitialsAvatar :name="person.full_name" size="sm" />
						<span class="flex min-w-0 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								person.full_name
							}}</span>
							<span v-if="person.locked" class="truncate text-sm text-ink-gray-6"
								>Outside your team</span
							>
						</span>
					</button>
					<span
						v-if="person.name === owner"
						class="shrink-0 rounded-full bg-brand-soft px-2.5 py-1 text-sm font-medium text-brand-ink"
						>Owner</span
					>
					<button
						v-else-if="picked.has(person.name) && !person.locked"
						type="button"
						class="tap shrink-0 rounded-control px-2 py-1 text-sm text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-9"
						@click="owner = person.name"
					>
						Make owner
					</button>
				</li>
			</ul>

			<p class="text-sm text-ink-gray-6">
				The owner is the Sales Person this {{ kind }} belongs to. Everyone ticked can open
				and update it.
			</p>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
			<div class="flex gap-2">
				<Button size="lg" class="btn-round flex-1" @click="open = false">Cancel</Button>
				<Button
					variant="solid"
					size="lg"
					class="btn-round flex-1"
					:loading="saving"
					:disabled="!owner || !changed"
					@click="save"
				>
					Save
				</Button>
			</div>
		</div>
	</BottomSheet>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { errorText, get, post } from "@/utils/api";
import { toast } from "@/utils/toast";

// v-model: open. `people` is the record's owner and assignees ({ name, full_name, is_owner }).
// Emits "saved" with the new people.
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
	people: { type: Array, default: () => [] },
});
const emit = defineEmits(["saved"]);

const kind = props.doctype === "CRM Deal" ? "deal" : "lead";
const team = ref(null);
const query = ref("");
const owner = ref("");
const picked = ref(new Set());
const saving = ref(false);
const error = ref("");

const startOwner = () => props.people.find((p) => p.is_owner)?.name || "";
const startPicked = () => new Set(props.people.map((p) => p.name));

// the team first in name order; people assigned from outside the team show too, but stay as they are
const everyone = computed(() => {
	const inTeam = new Set((team.value || []).map((p) => p.name));
	const outside = props.people
		.filter((p) => !inTeam.has(p.name))
		.map((p) => ({ ...p, locked: true }));
	return [
		...outside,
		...(team.value || []).map((p) => ({ name: p.name, full_name: p.full_name || p.name })),
	];
});
const shown = computed(() => {
	const q = query.value.trim().toLowerCase();
	return q
		? everyone.value.filter((p) => p.full_name.toLowerCase().includes(q))
		: everyone.value;
});
const changed = computed(() => {
	const before = startPicked();
	return (
		owner.value !== startOwner() ||
		before.size !== picked.value.size ||
		[...picked.value].some((user) => !before.has(user))
	);
});

watch(open, async (value) => {
	if (!value) return;
	owner.value = startOwner();
	picked.value = startPicked();
	query.value = "";
	error.value = "";
	if (team.value) return;
	try {
		team.value = await get("sales_one.api.pipeline.get_assignees");
	} catch (e) {
		team.value = [];
		error.value = errorText(e, "Your team couldn't be loaded. Try again.");
	}
});

function toggle(user) {
	const next = new Set(picked.value);
	if (next.has(user)) next.delete(user);
	else next.add(user);
	// nobody owns it yet: the first person ticked does
	if (!owner.value && next.has(user)) owner.value = user;
	picked.value = next;
}

watch(owner, (user) => user && picked.value.add(user));

async function save() {
	saving.value = true;
	error.value = "";
	try {
		const people = await post("sales_one.api.pipeline.assign", {
			doctype: props.doctype,
			name: props.name,
			owner: owner.value,
			users: [...picked.value],
		});
		toast.success("Saved who works on it");
		open.value = false;
		emit("saved", people);
	} catch (e) {
		error.value = errorText(e, "That couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}
</script>

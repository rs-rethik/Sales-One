<template>
	<BottomSheet
		v-model="open"
		title="Choose contact"
		:subtitle="customerName ? `At ${customerName}` : ''"
	>
		<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<template v-if="contacts.length">
				<div class="relative">
					<LucideSearch
						class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-gray-5"
					/>
					<input
						v-model="text"
						type="search"
						class="field !pl-10"
						placeholder="Name or mobile number"
						aria-label="Search contacts"
						autocomplete="off"
					/>
				</div>
				<SectionLabel label="Contacts at this customer" />
				<div role="radiogroup" class="flex flex-col gap-2">
					<button
						v-for="row in shown"
						:key="row.name"
						type="button"
						role="radio"
						:aria-checked="row.name === selected"
						class="flex w-full items-center gap-3 rounded-card border px-4 py-3 text-left"
						:class="
							row.name === selected
								? 'border-brand bg-surface-green-1'
								: 'border-outline-gray-2 bg-surface-base hover:bg-surface-gray-1 active:bg-surface-gray-2'
						"
						@click="emit('pick', row)"
					>
						<InitialsAvatar :name="row.full_name || row.name" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="flex items-center gap-2">
								<span class="truncate text-base font-medium text-ink-gray-9">{{
									row.full_name || row.name
								}}</span>
								<span
									v-if="row.is_primary_contact"
									class="shrink-0 rounded-full bg-surface-green-2 px-2 py-px text-xs font-semibold text-ink-green-8"
									>Main</span
								>
							</span>
							<span class="truncate text-sm text-ink-gray-6">{{
								[row.designation, row.mobile_no].filter(Boolean).join(" · ") ||
								"No mobile saved"
							}}</span>
							<span v-if="row.last_deal" class="text-sm text-ink-gray-6"
								>Last deal {{ shortDate(row.last_deal) }}</span
							>
						</span>
						<LucideCircleDot
							v-if="row.name === selected"
							class="size-5 shrink-0 text-brand-ink"
						/>
						<LucideCircle v-else class="size-5 shrink-0 text-ink-gray-4" />
					</button>
					<p v-if="!shown.length" class="px-1 text-base text-ink-gray-6">
						No contact matches “{{ text.trim() }}”.
					</p>
				</div>
				<hr class="border-outline-gray-1" />
			</template>

			<!-- a new person: CRM makes the Contact with the deal -->
			<SectionLabel label="New contact" />
			<FormField v-slot="{ id }" label="Mobile">
				<MobileInput :id="id" v-model="person.mobile_no" />
			</FormField>
			<FormField v-slot="{ id }" label="Name">
				<input
					:id="id"
					v-model="person.name"
					type="text"
					class="field"
					placeholder="Full name"
					autocomplete="off"
				/>
			</FormField>
			<FormField label="Role">
				<ChoicePills v-model="person.designation" :options="ROLES" />
			</FormField>
			<FormField v-slot="{ id }" label="Email (optional)">
				<EmailInput :id="id" v-model="person.email" placeholder="name@company.in" />
			</FormField>
			<Button
				variant="solid"
				size="lg"
				class="btn-lg w-full"
				:disabled="!newReady"
				@click="useNew"
			>
				Use this contact
			</Button>
		</div>
	</BottomSheet>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, reactive, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import EmailInput from "@/components/EmailInput.vue";
import FormField from "@/components/FormField.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import MobileInput from "@/components/MobileInput.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import { emailProblem } from "@/utils/email";
import { ROLES, shortDate } from "@/utils/quickDeal";

// The deal's contact: one of the customer's people, or a new person (mobile and name).
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	customerName: { type: String, default: "" },
	contacts: { type: Array, default: () => [] },
	selected: { type: String, default: "" },
	// the new person typed before, to edit
	draft: { type: Object, default: null },
});
const emit = defineEmits(["pick", "new"]);

const text = ref("");
const person = reactive({ mobile_no: "", name: "", designation: "", email: "" });

const digits = (value) => String(value || "").replace(/\D/g, "");
const shown = computed(() => {
	const words = text.value.trim().toLowerCase();
	if (!words) return props.contacts;
	return props.contacts.filter(
		(row) =>
			(row.full_name || row.name).toLowerCase().includes(words) ||
			(digits(words) && digits(row.mobile_no).includes(digits(words)))
	);
});
const newReady = computed(
	() =>
		digits(person.mobile_no).length >= 10 && person.name.trim() && !emailProblem(person.email)
);

function useNew() {
	const [first, ...rest] = person.name.trim().split(/\s+/);
	emit("new", {
		first_name: first,
		last_name: rest.join(" "),
		full_name: person.name.trim(),
		mobile_no: person.mobile_no,
		email: person.email.trim(),
		designation: person.designation,
	});
}

watch(open, (value) => {
	if (!value) return;
	text.value = "";
	Object.assign(person, {
		mobile_no: props.draft?.mobile_no || "",
		name: props.draft?.full_name || "",
		designation: props.draft?.designation || "",
		email: props.draft?.email || "",
	});
});
</script>

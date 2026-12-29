<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Edit deal"
			:subtitle="deal?.title"
			back="Back"
			:back-to="dealPage"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div v-if="loading" class="flex flex-col gap-4" aria-busy="true">
				<div
					v-for="row in 4"
					:key="row"
					class="h-14 animate-pulse rounded-card bg-surface-gray-2"
				/>
			</div>
			<div v-else-if="!deal" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ loadError }}</p>
				<Button @click="load">Try again</Button>
			</div>
			<div v-else class="form-page">
				<div class="form-columns">
					<div>
						<FormCard title="Customer">
							<div class="grid gap-4 md:grid-cols-2">
								<FormField
									v-slot="{ id }"
									label="Company"
									hint="Its quotations and orders are for this customer, so it stays."
								>
									<LockedText :id="id" :text="deal.organization || 'Not set'" />
								</FormField>
								<FormField v-if="deal.territory" v-slot="{ id }" label="Territory">
									<LockedText :id="id" :text="deal.territory" />
								</FormField>
							</div>
						</FormCard>
						<FormCard title="Contact">
							<p class="-mb-1 text-sm font-medium text-ink-gray-8 md:hidden">
								Contact
							</p>
							<div
								v-if="contact"
								class="flex items-center gap-3 rounded-card border border-outline-gray-2 bg-surface-base px-4 py-3"
							>
								<InitialsAvatar :name="contact.full_name || contact.name" />
								<span class="flex min-w-0 flex-1 flex-col">
									<span class="truncate text-base font-medium text-ink-gray-9">{{
										contact.full_name || contact.name
									}}</span>
									<span class="truncate text-sm text-ink-gray-6">{{
										[
											contact.designation,
											contact.mobile_no,
											contact.email_id || contact.email,
											contact.isNew && "new contact",
										]
											.filter(Boolean)
											.join(" · ") || "No mobile saved"
									}}</span>
								</span>
								<button
									type="button"
									class="rounded-control px-2 py-1 text-sm font-semibold text-brand-ink hover:bg-surface-gray-2 active:bg-surface-gray-3"
									@click="picking = true"
								>
									Change
								</button>
							</div>
							<button
								v-else
								type="button"
								class="flex w-full items-center gap-3 rounded-card border border-dashed border-outline-gray-3 px-4 py-4 text-left text-base font-medium text-brand-ink hover:bg-surface-gray-1"
								@click="picking = true"
							>
								<LucideUserPlus class="size-4" /> Choose the contact
							</button>
						</FormCard>
					</div>
					<div>
						<FormCard title="Deal">
							<FormField
								v-slot="{ id }"
								:label="
									deal.needs_closing_date
										? 'Expected closing date'
										: 'Expected closing date · optional'
								"
							>
								<!-- a date already past stays until it is changed -->
								<DateField
									:id="id"
									v-model="form.expected_closure_date"
									:min="today"
									label="Expected closing date"
									:clearable="!deal.needs_closing_date"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="Source">
								<SelectField
									:id="id"
									v-model="form.source"
									:options="sources"
									label="Source"
									placeholder="Not known"
									allow-empty
								/>
							</FormField>
							<FormField v-slot="{ id }" label="Probability (%)">
								<input
									:id="id"
									v-model="form.probability"
									type="number"
									inputmode="decimal"
									min="0"
									max="100"
									class="field"
								/>
							</FormField>
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>
		<FormFooter
			v-if="deal"
			label="Save changes"
			wide
			:note="note"
			:error="error"
			:loading="saving"
			:disabled="!hasChanges || Boolean(problem)"
			@submit="save"
		/>
		<DealContactSheet
			v-if="deal"
			v-model="picking"
			:customer-name="deal.organization || ''"
			:contacts="deal.contacts"
			:selected="person ? '' : form.contact"
			:draft="person"
			@pick="pick"
			@new="useNew"
		/>
	</div>
</template>

<script setup>
// A deal's details, changed after it was saved (sales_one/deal_edit.py). Only the changed fields are
// checked and sent. Its products, stage and team are changed on the deal's own page.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import DealContactSheet from "@/components/DealContactSheet.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import LockedText from "@/components/LockedText.vue";
import PageBody from "@/components/PageBody.vue";
import SelectField from "@/components/SelectField.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { goBack } from "@/utils/back";
import { dropKept } from "@/utils/kept";
import { formOptions, loadFormOptions } from "@/utils/options";
import { toast } from "@/utils/toast";

const props = defineProps({ name: { type: String, required: true } });
const router = useRouter();
const dealPage = { name: "Deal", params: { name: props.name } };
const today = dayjs().format("YYYY-MM-DD");

const deal = ref(null);
const loading = ref(false);
const loadError = ref("");
const form = reactive({ expected_closure_date: "", source: "", probability: "", contact: "" });
// a new person typed in the sheet, in place of a saved contact
const person = ref(null);
const picking = ref(false);
const saving = ref(false);
const error = ref("");

const contact = computed(
	() => person.value || deal.value.contacts.find((row) => row.name === form.contact)
);
function pick(row) {
	person.value = null;
	form.contact = row.name;
	picking.value = false;
}
function useNew(typed) {
	person.value = { ...typed, isNew: true };
	picking.value = false;
}

const changes = computed(() => {
	if (!deal.value) return {};
	const saved = deal.value.values;
	const changed = Object.fromEntries(
		Object.entries(form).filter(([field, value]) =>
			field === "probability"
				? Number(value || 0) !== saved[field]
				: (value || "") !== saved[field]
		)
	);
	if ("probability" in changed) changed.probability = Number(form.probability || 0);
	if (person.value) {
		delete changed.contact;
		const { first_name, last_name, mobile_no, email, designation } = person.value;
		changed.person = { first_name, last_name, mobile_no, email, designation };
	}
	return changed;
});
const hasChanges = computed(() => Object.keys(changes.value).length > 0);
const problem = computed(() => {
	const { expected_closure_date: closing, probability } = changes.value;
	if (closing === "" && deal.value.needs_closing_date) return "Pick the expected closing date.";
	if (closing && closing < today) return "The expected closing date can't be in the past.";
	if (probability !== undefined && !(probability >= 0 && probability <= 100))
		return "The probability is between 0 and 100.";
	return "";
});
const note = computed(() => (hasChanges.value ? problem.value : "Nothing changed yet."));

// the deal's own source stays a choice, even when the list no longer has it
const sources = computed(() => {
	const own = deal.value.values.source;
	return !own || formOptions.sources.includes(own)
		? formOptions.sources
		: [own, ...formOptions.sources];
});

async function load() {
	loading.value = true;
	try {
		const [details] = await Promise.all([
			get("sales_one.api.pipeline.get_deal_details", { name: props.name }),
			loadFormOptions(),
		]);
		Object.assign(form, details.values);
		deal.value = details;
	} catch (e) {
		loadError.value = errorText(e, "The deal couldn't be opened. Try again.");
	} finally {
		loading.value = false;
	}
}

async function save() {
	saving.value = true;
	error.value = "";
	try {
		const { known } = await post("sales_one.api.pipeline.update_deal", {
			name: props.name,
			values: changes.value,
		});
		// the deal's page must not show the old details first
		dropKept(`CRM Deal:${props.name}`);
		toast.success(
			known ? `Deal saved with ${known}, who already has that number or email` : "Deal saved"
		);
		goBack(router, dealPage);
	} catch (e) {
		error.value = errorText(e, "The changes couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

load();
</script>

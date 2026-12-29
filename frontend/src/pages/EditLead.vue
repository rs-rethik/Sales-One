<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Edit lead"
			:subtitle="lead?.title"
			back="Back"
			:back-to="leadPage"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div v-if="loading" class="flex flex-col gap-4" aria-busy="true">
				<div
					v-for="row in 6"
					:key="row"
					class="h-14 animate-pulse rounded-card bg-surface-gray-2"
				/>
			</div>
			<div v-else-if="!lead" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ loadError }}</p>
				<Button @click="load">Try again</Button>
			</div>
			<template v-else>
				<div class="form-page">
					<div class="form-columns">
						<div>
							<FormCard title="Contact">
								<FormField
									v-slot="{ id }"
									label="Mobile"
									:hint="looking ? LOOKING : ''"
								>
									<MobileInput :id="id" v-model="form.mobile_no" />
								</FormField>
								<section
									v-if="found"
									role="status"
									class="flex flex-col items-start gap-3 rounded-card bg-surface-amber-1 p-4"
								>
									<p class="text-base text-ink-gray-9">{{ foundText }}</p>
									<Button v-if="foundPage" @click="router.push(foundPage)">
										Open the {{ found.kind }}
									</Button>
								</section>
								<div class="grid gap-4 md:grid-cols-2">
									<FormField v-slot="{ id }" label="Name">
										<input
											:id="id"
											v-model="form.first_name"
											type="text"
											class="field"
											placeholder="Senthil Kumar"
										/>
									</FormField>
									<FormField v-slot="{ id }" label="Job title · optional">
										<input
											:id="id"
											v-model="form.job_title"
											type="text"
											class="field"
											placeholder="Purchase Manager"
										/>
									</FormField>
									<FormField v-slot="{ id }" label="Email" class="md:col-span-2">
										<EmailInput :id="id" v-model="form.email" />
									</FormField>
								</div>
							</FormCard>
							<FormCard title="Company">
								<div class="grid gap-4 md:grid-cols-2">
									<GstinField v-model="form.gstin" @found="onGstFound" />
									<FormField v-slot="{ id }" label="Company">
										<CompanyInput
											:id="id"
											v-model="form.organization"
											:locked="companyLocked"
											placeholder="Velan Fabrics"
										/>
									</FormField>
									<!-- the territory decides who sees the lead: shown, not changed here -->
									<FormField
										v-if="lead.territory"
										v-slot="{ id }"
										label="Territory"
										hint="Set when the lead was made. It can't be changed here."
									>
										<LockedText :id="id" :text="lead.territory" />
									</FormField>
								</div>
							</FormCard>
						</div>
						<div>
							<FormCard title="Lead">
								<FormField v-slot="{ id }" label="Lead temperature">
									<ChoicePills
										:id="id"
										v-model="form.lead_temperature"
										:options="['Hot', 'Warm', 'Cold']"
										aria-label="Lead temperature"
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
								<FormField
									v-if="atEvent"
									v-slot="{ id }"
									label="Exhibition / Event name"
									hint="Set by the office."
								>
									<LockedText :id="id" :text="eventName || 'Not set yet'" />
								</FormField>
							</FormCard>
						</div>
					</div>
				</div>
			</template>
		</PageBody>
		<FormFooter
			v-if="lead"
			label="Save changes"
			wide
			:note="note"
			:error="error"
			:loading="saving"
			:disabled="!hasChanges || Boolean(problem)"
			@submit="save"
		/>
	</div>
</template>

<script setup>
// A lead's details, changed after it was saved (sales_one/lead_edit.py). Only the changed fields are
// checked and sent, so something old on the lead (no temperature, an odd number) never stops a save.
import { Button } from "frappe-ui";
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import ChoicePills from "@/components/ChoicePills.vue";
import CompanyInput from "@/components/CompanyInput.vue";
import EmailInput from "@/components/EmailInput.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import GstinField from "@/components/GstinField.vue";
import LockedText from "@/components/LockedText.vue";
import MobileInput from "@/components/MobileInput.vue";
import PageBody from "@/components/PageBody.vue";
import SelectField from "@/components/SelectField.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { goBack } from "@/utils/back";
import { emailProblem } from "@/utils/email";
import { dropKept } from "@/utils/kept";
import { formOptions, loadFormOptions } from "@/utils/options";
import { mobileComplete, mobileFromText } from "@/utils/phone";
import { toast } from "@/utils/toast";

const LOOKING = "Looking up the number…";
const props = defineProps({ name: { type: String, required: true } });
const router = useRouter();
const leadPage = { name: "Lead", params: { name: props.name } };

const lead = ref(null);
const loading = ref(false);
const loadError = ref("");
const form = reactive({
	mobile_no: "",
	first_name: "",
	job_title: "",
	gstin: "",
	organization: "",
	email: "",
	source: "",
	lead_temperature: "",
});
const found = ref(null);
const looking = ref(false);
const saving = ref(false);
const error = ref("");
// the company name came from a GSTIN typed here: locked until the GSTIN changes, as on New lead
const companyFromGst = ref(false);
let timer = null;
let latest = 0;

// the number box writes an old number its own way ("+91 98…"): only other digits are a change
const same = {
	mobile_no: (a, b) => mobileFromText(a) === mobileFromText(b),
	gstin: (a, b) => plainGstin(a) === plainGstin(b),
};
const plainGstin = (text) => text.replace(/\s/g, "").toUpperCase();
const isChanged = (field) => {
	const [typed, before] = [form[field].trim(), lead.value.values[field]];
	return same[field] ? !same[field](typed, before) : typed !== before;
};
const changes = computed(() =>
	lead.value
		? Object.fromEntries(
				Object.keys(form)
					.filter(isChanged)
					.map((field) => [field, form[field].trim()])
		  )
		: {}
);
const hasChanges = computed(() => Object.keys(changes.value).length > 0);

const problem = computed(() => {
	const changed = changes.value;
	if ("mobile_no" in changed && !mobileComplete(changed.mobile_no))
		return "Type the full mobile number.";
	if (found.value?.kind === "deal") return "This number is on an open deal. Type another one.";
	if (changed.first_name === "") return "Type the person's name.";
	if (changed.email && emailProblem(changed.email)) return "Check the email address.";
	if (changed.lead_temperature === "") return "Pick the lead temperature: Hot, Warm or Cold.";
	return "";
});
const note = computed(() => (hasChanges.value ? problem.value : "Nothing changed yet."));

// a lead with a GSTIN has its registered name: it changes with the GSTIN
const companyLocked = computed(
	() =>
		companyFromGst.value ||
		Boolean(lead.value.values.gstin && lead.value.values.organization && !isChanged("gstin"))
);

// the lead's own source stays a choice, even when the list no longer has it
const sources = computed(() => {
	const own = lead.value.values.source;
	return !own || formOptions.sources.includes(own)
		? formOptions.sources
		: [own, ...formOptions.sources];
});
const atEvent = computed(
	() => Boolean(formOptions.event) && form.source === formOptions.event.source
);
// a lead newly put at an exhibition gets the current event; one that was there keeps its own
const eventName = computed(() =>
	"source" in changes.value ? formOptions.event.name : lead.value.event_name
);

const foundText = computed(() => {
	const { kind, title, organization, owner_name, restricted } = found.value;
	if (kind === "contact")
		return `This number belongs to a contact of ${organization}. You can still save it here.`;
	const record = restricted
		? `This number is already with ${owner_name || "another Sales Person"}, as a ${kind}.`
		: `This number is already on the ${kind} ${title}${
				owner_name ? ` (${owner_name}'s)` : ""
		  }.`;
	return kind === "deal" ? record : `${record} You can still save it here.`;
});
const foundPage = computed(() => {
	const { kind, name, restricted } = found.value;
	if (kind === "contact" || restricted) return null;
	return { name: kind === "deal" ? "Deal" : "Lead", params: { name } };
});

watch(
	() => changes.value.mobile_no,
	(mobile) => {
		clearTimeout(timer);
		const ticket = ++latest;
		found.value = null;
		looking.value = false;
		if (!mobile || !mobileComplete(mobile)) return;
		timer = setTimeout(async () => {
			looking.value = true;
			try {
				const { existing } = await get("sales_one.api.create.lookup_mobile", { mobile });
				if (ticket === latest) found.value = existing;
			} catch {
				// the server checks the number again on save
			} finally {
				if (ticket === latest) looking.value = false;
			}
		}, 400);
	}
);
onBeforeUnmount(() => clearTimeout(timer));

// GstinField: the GSTIN's company replaces the lead's; a customer's contact fills only empty fields.
// null opens the Company field again.
function onGstFound(result) {
	companyFromGst.value = Boolean(result);
	if (!result) return;
	form.organization = result.organization;
	if (!result.contact) return;
	if (!form.first_name.trim()) form.first_name = result.contact.name;
	if (!form.email.trim()) form.email = result.contact.email;
}

async function load() {
	loading.value = true;
	loadError.value = "";
	try {
		const [details] = await Promise.all([
			get("sales_one.api.pipeline.get_lead_details", { name: props.name }),
			loadFormOptions(),
		]);
		Object.assign(form, details.values);
		lead.value = details;
	} catch (e) {
		loadError.value = errorText(e, "The lead couldn't be opened. Try again.");
	} finally {
		loading.value = false;
	}
}

async function save() {
	saving.value = true;
	error.value = "";
	try {
		const result = await post("sales_one.api.pipeline.update_lead", {
			name: props.name,
			values: changes.value,
		});
		if (result.existing) {
			found.value = result.existing;
			return;
		}
		// the lead's page must not show the old details first
		dropKept(`CRM Lead:${props.name}`);
		toast.success("Lead saved");
		goBack(router, leadPage);
	} catch (e) {
		error.value = errorText(e, "The changes couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

load();
</script>

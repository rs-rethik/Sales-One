<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody title="New deal" subtitle="Business you expect to win" back="Back" width="sm">
			<ExistingRecord
				v-if="found"
				:found="found"
				@deal="useOrganization(found.organization)"
			/>

			<!-- 1. organisation: an existing one shows what the CRM knows, a new one asks for it -->
			<SectionLabel label="Organisation" />
			<section v-if="organization" class="panel flex flex-col">
				<div class="flex items-center gap-3 px-4 py-3">
					<InitialsAvatar :name="organization.title" size="sm" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base font-medium text-ink-gray-9">{{
							organization.title
						}}</span>
						<span class="text-sm text-ink-gray-6">{{
							organization.name ? "In the CRM" : "New organisation"
						}}</span>
					</span>
					<button
						type="button"
						class="rounded-control px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
						@click="changeOrganization"
					>
						Change
					</button>
				</div>

				<template v-if="organization.name">
					<div
						v-if="!details"
						class="mx-4 mb-4 h-16 animate-pulse rounded-field bg-surface-gray-2"
						aria-busy="true"
					/>
					<dl
						v-else-if="facts.length"
						class="grid grid-cols-2 gap-x-4 gap-y-3 border-t border-outline-gray-1 px-4 py-3"
					>
						<div v-for="fact in facts" :key="fact.label" class="flex min-w-0 flex-col">
							<dt class="text-sm text-ink-gray-5">{{ fact.label }}</dt>
							<dd class="truncate text-base text-ink-gray-9">{{ fact.value }}</dd>
						</div>
					</dl>
					<p
						v-else
						class="border-t border-outline-gray-1 px-4 py-3 text-sm text-ink-gray-6"
					>
						No other details saved for it yet.
					</p>
				</template>

				<div v-else class="flex flex-col gap-4 border-t border-outline-gray-1 px-4 py-4">
					<FormField v-slot="{ id }" label="Website">
						<input
							:id="id"
							v-model="newOrg.website"
							type="url"
							inputmode="url"
							class="field"
							placeholder="prakashknits.in"
						/>
					</FormField>
					<div class="grid grid-cols-2 gap-3">
						<FormField v-slot="{ id }" label="Industry">
							<SelectField
								:id="id"
								v-model="newOrg.industry"
								:options="options.industries"
								label="Industry"
							/>
						</FormField>
						<FormField v-slot="{ id }" label="Territory">
							<SelectField
								:id="id"
								v-model="newOrg.territory"
								:options="options.territories"
								label="Territory"
							/>
						</FormField>
					</div>
					<FormField v-if="options.employee_ranges.length" label="Employees">
						<ChoicePills
							v-model="newOrg.no_of_employees"
							:options="options.employee_ranges"
						/>
					</FormField>
					<FormField v-slot="{ id }" label="Annual revenue (₹)">
						<input
							:id="id"
							v-model="newOrg.annual_revenue"
							type="number"
							min="0"
							inputmode="decimal"
							class="field tabular-nums"
							placeholder="0"
						/>
					</FormField>
				</div>
			</section>
			<FormField v-else v-slot="{ id }" label="Organisation name">
				<input
					:id="id"
					v-model="orgText"
					type="search"
					class="field"
					placeholder="Search or type a new name"
					autocomplete="off"
				/>
				<ul v-if="orgText.trim()" class="panel flex flex-col">
					<li v-for="row in orgRows" :key="row.name">
						<button
							type="button"
							class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
							@click="useOrganization(row.name, row.organization_name)"
						>
							<InitialsAvatar :name="row.organization_name" size="sm" />
							<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
								row.organization_name
							}}</span>
							<span class="shrink-0 text-sm text-ink-gray-5">{{
								row.territory
							}}</span>
						</button>
					</li>
					<li v-if="!orgExact">
						<button
							type="button"
							class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left text-base font-medium text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
							:class="!orgRows.length && 'border-t-0'"
							@click="newOrganization"
						>
							<LucidePlus class="size-4" /> New organisation “{{ orgText.trim() }}”
						</button>
					</li>
				</ul>
			</FormField>

			<!-- 2. contact: someone already saved, or a new person -->
			<SectionLabel label="Contact" />
			<section v-if="contact" class="panel flex flex-col">
				<div class="flex items-center gap-3 px-4 py-3">
					<InitialsAvatar :name="contact.full_name || contact.name" size="sm" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base font-medium text-ink-gray-9">{{
							contact.full_name || contact.name
						}}</span>
						<span class="truncate text-sm text-ink-gray-6">{{
							contact.designation || contact.company_name || "Saved contact"
						}}</span>
					</span>
					<button
						type="button"
						class="rounded-control px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
						@click="contact = null"
					>
						Change
					</button>
				</div>
				<dl
					class="grid grid-cols-2 gap-x-4 gap-y-3 border-t border-outline-gray-1 px-4 py-3"
				>
					<div class="flex min-w-0 flex-col">
						<dt class="text-sm text-ink-gray-5">Mobile</dt>
						<dd class="truncate text-base tabular-nums text-ink-gray-9">
							{{ contact.mobile_no || "—" }}
						</dd>
					</div>
					<div class="flex min-w-0 flex-col">
						<dt class="text-sm text-ink-gray-5">Email</dt>
						<dd class="truncate text-base text-ink-gray-9">
							{{ contact.email_id || "—" }}
						</dd>
					</div>
				</dl>
			</section>

			<section v-else-if="newContact" class="panel flex flex-col gap-4 p-4">
				<div class="flex items-center justify-between">
					<span class="text-base font-medium text-ink-gray-9">New contact</span>
					<button
						type="button"
						class="rounded-control px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
						@click="newContact = false"
					>
						Search instead
					</button>
				</div>
				<div class="grid grid-cols-2 gap-3">
					<FormField v-slot="{ id }" label="First name">
						<input
							:id="id"
							v-model="form.first_name"
							type="text"
							class="field"
							placeholder="Senthil"
						/>
					</FormField>
					<FormField v-slot="{ id }" label="Last name">
						<input
							:id="id"
							v-model="form.last_name"
							type="text"
							class="field"
							placeholder="Kumar"
						/>
					</FormField>
				</div>
				<FormField v-slot="{ id }" label="Mobile">
					<MobileInput :id="id" v-model="form.mobile_no" />
				</FormField>
				<FormField v-slot="{ id }" label="Email">
					<EmailInput
						:id="id"
						v-model="form.email"
						placeholder="senthil@prakashknits.in"
					/>
				</FormField>
			</section>

			<template v-else>
				<FormField v-slot="{ id }" label="Find the contact">
					<input
						:id="id"
						v-model="contactText"
						type="search"
						class="field"
						placeholder="Name, mobile or email"
						autocomplete="off"
					/>
				</FormField>
				<section class="panel flex flex-col">
					<p
						v-if="!contactText.trim() && contactRows.length && organization"
						class="px-4 pb-1 pt-3 text-sm text-ink-gray-6"
					>
						People at {{ organization.title }}
					</p>
					<button
						v-for="row in contactRows"
						:key="row.name"
						type="button"
						class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-left first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="pickContact(row)"
					>
						<InitialsAvatar :name="row.full_name || row.name" size="sm" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								row.full_name || row.name
							}}</span>
							<span class="truncate text-sm text-ink-gray-6">{{
								contactLine(row)
							}}</span>
						</span>
					</button>
					<button
						type="button"
						class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-3 text-left text-base font-medium text-brand-ink first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="startNewContact"
					>
						<LucidePlus class="size-4" />
						{{
							contactText.trim()
								? `New contact “${contactText.trim()}”`
								: "New contact"
						}}
					</button>
				</section>
			</template>

			<!-- 3. the deal: its products (at least one), source and an existing customer -->
			<SectionLabel label="Deal" />
			<CaptureProducts v-model="items" simple title="Products" />
			<FormField
				v-if="formOptions.can_pick_customer"
				v-slot="{ id }"
				label="Existing customer"
			>
				<CustomerPicker :id="id" v-model="customer" />
			</FormField>
			<FormField v-slot="{ id }" label="Source">
				<SelectField
					:id="id"
					v-model="form.source"
					:options="formOptions.sources"
					label="Source"
					placeholder="Not known"
					allow-empty
				/>
			</FormField>
			<div class="grid grid-cols-2 gap-3">
				<FormField v-slot="{ id }" label="Expected value (₹)">
					<input
						:id="id"
						v-model="form.expected_deal_value"
						type="number"
						min="0"
						inputmode="decimal"
						class="field tabular-nums"
						:placeholder="productsTotal ? String(productsTotal) : '0'"
					/>
				</FormField>
				<FormField v-slot="{ id }" label="Expected closing">
					<input
						:id="id"
						v-model="form.expected_closure_date"
						type="date"
						:min="today"
						class="field"
					/>
				</FormField>
			</div>
		</PageBody>
		<FormFooter
			label="Save deal"
			:note="footerNote"
			:error="error"
			:loading="saving"
			:disabled="!ready"
			@submit="save"
		/>
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { computed, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import CaptureProducts from "@/components/CaptureProducts.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import CustomerPicker from "@/components/CustomerPicker.vue";
import ExistingRecord from "@/components/ExistingRecord.vue";
import EmailInput from "@/components/EmailInput.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import MobileInput from "@/components/MobileInput.vue";
import PageBody from "@/components/PageBody.vue";
import SelectField from "@/components/SelectField.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import { refreshCounts } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { emailProblem } from "@/utils/email";
import { money } from "@/utils/format";
import { formOptions, loadFormOptions } from "@/utils/options";

const route = useRoute();
const router = useRouter();
const today = dayjs().format("YYYY-MM-DD");

const organization = ref(null); // { name, title }: name is empty for a new one
const details = ref(null); // what the CRM has on an existing organisation
const orgText = ref("");
const orgRows = ref([]);
const options = reactive({ industries: [], territories: [], employee_ranges: [] });
const newOrg = reactive({
	website: "",
	industry: "",
	territory: "",
	no_of_employees: "",
	annual_revenue: "",
});

const contact = ref(null); // a saved contact
const newContact = ref(false);
const contactText = ref("");
const contactRows = ref([]);
const form = reactive({
	first_name: "",
	last_name: "",
	mobile_no: route.query.mobile || "",
	email: "",
	expected_deal_value: "",
	expected_closure_date: "",
	source: "",
});
const items = ref([]); // the catalogue's lines: item_code, qty, rate
const customer = ref(null); // an existing ERPNext customer, picked or not

const found = ref(null);
const saving = ref(false);
const error = ref("");
let orgTimer = null;
let contactTimer = null;

const orgExact = computed(() =>
	orgRows.value.some(
		(r) => r.organization_name.toLowerCase() === orgText.value.trim().toLowerCase()
	)
);
const facts = computed(() => {
	const d = details.value || {};
	return [
		{ label: "Website", value: d.website },
		{ label: "Industry", value: d.industry },
		{ label: "Territory", value: d.territory },
		{ label: "City", value: d.city },
		{ label: "Employees", value: d.no_of_employees },
		{
			label: "Annual revenue",
			value: d.annual_revenue ? money(d.annual_revenue, d.currency || "INR") : "",
		},
	].filter((f) => f.value);
});
const hasContact = computed(() =>
	Boolean(contact.value || (newContact.value && form.first_name.trim()))
);
const ratesMissing = computed(() => items.value.some((line) => line.rate == null));
// the expected value, when left empty, is the products' total before tax (sales_one/deal_form.py)
const productsTotal = computed(() =>
	items.value.reduce((sum, line) => sum + (Number(line.qty) || 0) * (Number(line.rate) || 0), 0)
);
const ready = computed(
	() =>
		Boolean(organization.value) &&
		hasContact.value &&
		!emailProblem(form.email) &&
		items.value.length > 0 &&
		!ratesMissing.value
);
const footerNote = computed(() => {
	if (ready.value) return "The deal starts at the first stage and is yours.";
	if (organization.value && hasContact.value)
		return items.value.length
			? "Type the rate for every product."
			: "Now add at least one product.";
	if (!organization.value && !hasContact.value)
		return "Add the organisation and the contact, in any order.";
	return !organization.value
		? "Now add the organisation."
		: "Now pick the contact, or add a new one with a first name.";
});
const contactLine = (row) =>
	[
		row.designation,
		row.mobile_no,
		row.email_id,
		row.company_name !== organization.value?.name && row.company_name,
	]
		.filter(Boolean)
		.join(" · ");

watch(orgText, (value) => {
	clearTimeout(orgTimer);
	if (!value.trim()) {
		orgRows.value = [];
		return;
	}
	orgTimer = setTimeout(async () => {
		try {
			orgRows.value = await get("sales_one.api.create.search_organizations", {
				text: value.trim(),
			});
		} catch {
			orgRows.value = [];
		}
	}, 250);
});

watch(contactText, (value) => {
	clearTimeout(contactTimer);
	contactTimer = setTimeout(() => loadContacts(value.trim()), 250);
});

async function loadContacts(text = "") {
	if (!text && !organization.value?.name) {
		contactRows.value = [];
		return;
	}
	try {
		contactRows.value = await get("sales_one.api.create.search_contacts", {
			text,
			organization: organization.value?.name || undefined,
		});
	} catch {
		contactRows.value = [];
	}
}

// Either one can come first: a picked contact keeps its place when the organisation is set.
async function useOrganization(name, title = name) {
	found.value = null;
	organization.value = { name, title };
	details.value = null;
	try {
		details.value = await get("sales_one.api.create.get_organization", { name });
		organization.value.title = details.value.title;
		if (!contactText.value.trim()) contactRows.value = details.value.contacts;
	} catch (e) {
		error.value = errorText(e, "The organisation couldn't be loaded. Try again.");
		details.value = {};
	}
}

async function newOrganization() {
	organization.value = { name: "", title: orgText.value.trim() };
	if (!contactText.value.trim()) contactRows.value = [];
	// a new organisation has no saved people yet: start with a new contact, unless one is picked
	if (!contact.value) newContact.value = true;
	if (!options.industries.length) {
		try {
			Object.assign(options, await get("sales_one.api.create.get_deal_options"));
		} catch {
			/* the lists stay empty; the name alone still makes the organisation */
		}
	}
}

function changeOrganization() {
	organization.value = null;
	details.value = null;
	if (!contactText.value.trim()) contactRows.value = [];
}

// A contact picked first brings their organisation with them, when it is in the CRM.
function pickContact(row) {
	contact.value = row;
	newContact.value = false;
	if (row.organization && !organization.value) useOrganization(row.organization);
}

function startNewContact() {
	const text = contactText.value.trim();
	newContact.value = true;
	if (!text) return;
	// what was typed in the search fills the matching field
	if (/^[\d\s+()-]+$/.test(text)) form.mobile_no = text;
	else if (text.includes("@")) form.email = text;
	else {
		const [first, ...rest] = text.split(/\s+/);
		form.first_name = first;
		form.last_name = rest.join(" ");
	}
}

async function save() {
	saving.value = true;
	error.value = "";
	found.value = null;
	const org = organization.value;
	const person = contact.value
		? { contact: contact.value.name }
		: {
				first_name: form.first_name,
				last_name: form.last_name,
				mobile_no: form.mobile_no,
				email: form.email,
		  };
	try {
		const result = await post("sales_one.api.create.create_deal", {
			values: {
				...(org.name
					? { organization: org.name }
					: { organization_name: org.title, ...newOrg }),
				...person,
				expected_deal_value: form.expected_deal_value,
				expected_closure_date: form.expected_closure_date,
				source: form.source,
				customer: customer.value?.name || "",
				items: items.value.map((line) => ({
					item_code: line.item_code,
					qty: line.qty || 0,
					rate: line.rate,
				})),
			},
		});
		if (result.existing) {
			found.value = result.existing;
			return;
		}
		refreshCounts();
		router.replace({ name: "Deal", params: { name: result.name } });
	} catch (e) {
		error.value = errorText(e, "The deal couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

if (route.query.organization) useOrganization(route.query.organization);
loadFormOptions().catch(() => {
	/* without the lists the form still saves: no source, no customer picker */
});
</script>

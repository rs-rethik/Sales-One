<template>
	<PageBody title="Profile" back="Back" :width="isRoomy ? 'lg' : 'sm'">
		<div v-if="loading && !profile" class="flex flex-col gap-3" aria-busy="true">
			<div class="h-40 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-56 animate-pulse rounded-card bg-surface-gray-2" />
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="profile">
			<div class="form-page">
				<div class="form-columns">
					<div>
						<!-- who they are -->
						<section
							class="panel flex flex-col items-center gap-3 px-5 py-6 text-center md:flex-row md:gap-5 md:text-left"
						>
							<Avatar
								:label="profile.full_name"
								:image="profile.user_image"
								size="3xl"
							/>
							<div
								class="flex flex-col items-center gap-1.5 md:flex-1 md:items-start"
							>
								<h2 class="text-xl font-semibold text-ink-gray-9">
									{{ profile.full_name }}
								</h2>
								<span
									class="rounded-full bg-brand-soft px-2.5 py-0.5 text-sm font-semibold text-brand-ink"
									>{{ profile.role }}</span
								>
							</div>
							<div
								class="flex flex-col items-center gap-1 text-base text-ink-gray-7 md:items-start"
							>
								<span class="flex items-center gap-2">
									<LucideMail
										class="size-4 text-ink-gray-5"
										aria-hidden="true"
									/>
									{{ profile.email }}
								</span>
								<span v-if="profile.mobile_no" class="flex items-center gap-2">
									<LucidePhone
										class="size-4 text-ink-gray-5"
										aria-hidden="true"
									/>
									{{ profile.mobile_no }}
								</span>
							</div>
						</section>

						<!-- where they sit at work -->
						<SectionCard title="Work">
							<dl
								v-if="facts.length"
								class="grid grid-cols-2 gap-x-4 gap-y-3.5 px-4 pb-4 pt-1 md:grid-cols-3"
							>
								<div
									v-for="fact in facts"
									:key="fact.label"
									class="min-w-0"
									:class="fact.wide && 'col-span-2'"
								>
									<dt class="text-xs font-medium text-ink-gray-5">
										{{ fact.label }}
									</dt>
									<dd class="break-words text-base font-medium text-ink-gray-9">
										{{ fact.value }}
									</dd>
								</div>
							</dl>
							<p
								v-if="!profile.sales_person"
								class="mx-4 mb-4 rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-gray-8"
							>
								Your user isn't linked to a Sales Person yet, so you see only
								records given to you. Ask the office to link your Employee record
								to one.
							</p>
						</SectionCard>
					</div>
					<div>
						<!-- security: one place for fingerprint login and password -->
						<h2 class="px-1 pt-2 text-sm md:sr-only font-semibold text-ink-gray-6">
							Security
						</h2>
						<PasskeyCard />
						<PasswordCard />
					</div>
				</div>
			</div>
		</template>
	</PageBody>
</template>

<script setup>
// The signed-in user's profile, from the avatar menu: who they are, their place at work (Sales
// Person, who they report to, region, Employee record), and their phone's security: fingerprint or
// face login, and password.
import dayjs from "dayjs";
import { Avatar, Button } from "frappe-ui";
import { computed, ref } from "vue";
import PageBody from "@/components/PageBody.vue";
import PasskeyCard from "@/components/PasskeyCard.vue";
import PasswordCard from "@/components/PasswordCard.vue";
import SectionCard from "@/components/SectionCard.vue";
import { isRoomy } from "@/desktop";
import { errorText, get } from "@/utils/api";

const profile = ref(null);
const loading = ref(false);
const error = ref("");

const facts = computed(() => {
	const p = profile.value;
	const employee = p.employee || {};
	return [
		{ label: "Sales Person", value: p.sales_person },
		{ label: "Reports to", value: p.reports_to },
		{ label: "Region", value: p.region.join(", "), wide: p.region.length > 2 },
		{ label: "Designation", value: employee.designation },
		{ label: "Employee ID", value: employee.name },
		{ label: "Department", value: employee.department },
		{ label: "Branch", value: employee.branch },
		{
			label: "Joined",
			value:
				employee.date_of_joining && dayjs(employee.date_of_joining).format("D MMM YYYY"),
		},
	].filter((fact) => fact.value);
});

async function load() {
	loading.value = true;
	error.value = "";
	try {
		profile.value = await get("sales_one.api.me.get_profile");
	} catch (e) {
		error.value = errorText(e, "Your profile couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}
load();
</script>

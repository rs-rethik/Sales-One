<template>
	<main class="min-h-0 flex-1 overflow-y-auto">
		<div class="page-frame flex flex-col pb-10 pt-3">
			<div class="page-col page-col-md flex flex-col gap-4">
				<!-- signed in, but not a Sales One user -->
				<section class="panel flex flex-col gap-3 p-5">
					<span
						class="grid size-10 place-items-center rounded-field bg-surface-amber-2 text-ink-amber-8"
					>
						<LucideLock class="size-5" />
					</span>
					<div class="flex flex-col gap-1">
						<h1 class="text-lg font-semibold text-ink-gray-9">
							You don't have access to Sales One yet
						</h1>
						<p class="text-base text-ink-gray-6">
							Ask your manager to give your user the Sales One User role, then sign
							in again.
						</p>
					</div>
				</section>
			</div>
		</div>
	</main>
</template>

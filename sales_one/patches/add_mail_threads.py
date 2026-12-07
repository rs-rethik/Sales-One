"""Email in Chat: add Communication.sales_one_thread with its indexes, then fill it for older mail in
a background job (a site can hold hundreds of thousands of emails)."""

import frappe

from sales_one.mail_threads import ensure_thread_field


def execute():
	ensure_thread_field()
	frappe.enqueue(
		"sales_one.mail_threads.fill_threads",
		queue="long",
		timeout=6 * 3600,
		job_id="sales_one_fill_mail_threads",
		deduplicate=True,
		enqueue_after_commit=True,
	)

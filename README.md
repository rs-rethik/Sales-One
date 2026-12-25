### Sales One

Everything a sales person needs, without Desk.

The `version-15` branch is the released app. It has:

- sign in with a password or a passkey, and the Profile page;
- leads: the list (Open, Converted, Lost), add a lead (visiting card scan, mobile number look-up, GSTIN,
  products), edit a lead, and convert a lead to a deal with the customer wizard;
- deals: the list by stage, the deal page (activity, details, products, files), status changes with
  Won and Lost, follow-ups, and the quick New deal form;
- stock: fabrics and colours with what is available, Favourites, Frequently searched, stock lists to
  share, and Ask AI where Jarvis is connected.

The rest of Sales One is on `develop` and comes in later releases.

### Installation

Sales One needs ERPNext, Frappe CRM and Pranera CRM (`version-15`) on the site first. Install it with
the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch version-15
bench install-app sales_one
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/sales_one
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mit

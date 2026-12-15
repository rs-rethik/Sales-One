### Sales One

Everything a sales person needs, without Desk.

The `version-15` branch is the released app. Its first release, v15.0.0, has the lead form only:
sign in (password or passkey), add a lead (visiting card scan, mobile number look-up, GSTIN, products
they're interested in) and open the saved lead. The rest of Sales One is on `develop` and comes in
later releases.

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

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

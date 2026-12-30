# Security policy

## Report privately

Email [the maintainer](mailto:shirishpatel1611@gmail.com?subject=Delta%20Desk%20security%20report) with the subject **Delta Desk security report**. Please avoid public issues and pull requests for undisclosed vulnerabilities.

Include the affected commit, the component or route, the expected behaviour and the impact. A minimal example using synthetic data is ideal. Remove credentials, cookies, broker identifiers, private order records and personal information.

If you exposed a credential, revoke or rotate it at the provider immediately. Removing it from a commit alone does not invalidate it.

## Scope and safe testing

Security fixes target the current main branch. There are no separately maintained release branches. Test only your own local instance with synthetic data. Avoid sending notifications or interacting with real accounts.

## Running the desk

The default server listens on the loopback interface. Keep it there for local use. Without an owner token, state-changing operations are open to anyone who can reach the server. The owner token leaves read endpoints and the WebSocket stream accessible. Restrict network access before using private data.

Keep local configuration in `.env` and runtime state in `data/`. Exclude both from screenshots, logs and container build contexts.

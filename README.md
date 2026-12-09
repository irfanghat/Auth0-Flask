### Auth0 Flask

#### Set up the project

Create and activate a Python virtual environment, then install the dependencies.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### Configure Auth0

Before testing the API, configure Auth0 to issue access tokens with the required permissions.

**Create an API**

1. Open the [Auth0 Dashboard](https://manage.auth0.com/dashboard).
2. Navigate to **Applications -> APIs**.
3. Select your API (or create one if it doesn't exist).
4. Set the API Identifier to match your Flask application's `AUTH0_AUDIENCE`.
5. Under the API's **Permissions** tab, define the permissions your API requires.

For this example, create:

| Permission | Description |
|---|---|
| `read:messages` | Allows reading messages |
| `admin:write` | Allows administrative write operations |

**Enable RBAC**

1. Open your API's **Settings** tab.
2. Locate **RBAC Settings**.
3. Enable **Enable RBAC**.
4. Enable **Add Permissions in the Access Token**.
5. Save your changes.

These settings allow Auth0 to evaluate permissions and include granted permissions in access tokens.

**Authorize the Machine-to-Machine application**

Defining permissions on an API does not automatically grant them to applications.

1. Navigate to **Applications -> Applications**.
2. Select your Machine-to-Machine application.
3. Open the **APIs** tab.
4. Locate your Flask API.
5. Authorize the application to access the API.
6. Grant the required permissions, such as `read:messages`.
7. Save your changes.

The application must be explicitly authorized to request these permissions.

> **Important:** For this example, we're using the Client Credentials Flow. Permissions must be granted to the Machine-to-Machine application. Assigning permissions to user roles is a separate authorization mechanism.

#### Test the API

To test protected endpoints, you need an access token.

**Get a test token**

1. Navigate to **Applications -> Applications**.
2. Select your Machine-to-Machine application.
3. Open its **APIs** tab.
4. Locate your Flask API.
5. Use the authorized API's test functionality to obtain an access token, or request one using the Client Credentials Flow.

You can also request a token directly:

```sh
curl --request POST \
  --url https://YOUR_AUTH0_DOMAIN/oauth/token \
  --header 'content-type: application/json' \
  --data '{
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "audience": "YOUR_API_IDENTIFIER",
    "grant_type": "client_credentials"
  }'
```

Replace the placeholders with your Auth0 application credentials and API identifier.

**Verify the token**

Decode your access token using [JWT.io](https://jwt.io/).

Check that it contains the expected authorization claims:

```json
{
  "aud": "YOUR_API_IDENTIFIER",
  "scope": "read:messages",
  "permissions": [
    "read:messages"
  ]
}
```

The exact claims depend on your Auth0 API configuration.

If permissions are missing:

- Verify that the M2M application is authorized for the API.
- Verify that `read:messages` is granted to the application.
- Verify that RBAC is enabled.
- Request a new access token after changing the configuration.

#### Make requests

Start the Flask application:

```sh
python app.py
```

**Public endpoint (no token required)**

```sh
curl http://localhost:5000/api/public
```

**Protected endpoint (token required)**

```sh
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  http://localhost:5000/api/private
```

**Permission-protected endpoint**

```sh
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  http://localhost:5000/api/admin
```

Replace `YOUR_ACCESS_TOKEN` with the access token obtained from Auth0.

#### Expected responses

| Endpoint | Authorization | Expected response |
|---|---|---|
| `/api/public` | None | `200 OK` |
| `/api/private` | Valid access token | `200 OK` |
| `/api/admin` | `read:messages` permission | `200 OK` |
| `/api/admin` | Missing permission | `403 Forbidden` |

**Authentication vs. Authorization**

- Authentication (`require_auth`) verifies the access token and establishes the caller's identity.
- Authorization (`require_scope`) checks whether the caller has the required permission.

A valid token does not automatically mean the caller is authorized to access every endpoint.
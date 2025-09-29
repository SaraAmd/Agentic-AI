const { createProxyMiddleware } = require('http-proxy-middleware');

/*
This file configures a proxy middleware to enable communication between the
React client server and Quart backend server during development by utilizing
the 'http-proxy-middleware' package. The createProxyMiddleware function is used
to create a proxy server that forwards requests sent to the React development
server to the Quart backend.

- `target`: Specifies the URL of the Quart backend (http://localhost:5000).
- `changeOrigin`: Sets the `Host` header to the target URL's host.
- `pathFilter`: Filters requests to be proxied based on their paths. In this
    case, requests with paths starting with `/api` or `/auth` will be forwarded
    to the Quart backend.

This setup enables the React frontend to make API requests to the Quart backend
without encountering cross-origin issues during development. Note that this
configuration is not used in deployment.

This approach was chosen over configuring the `proxy` field in `package.json`,
as doing so caused errors and/or undesired behavior between the different
development environments used by this group.

See also: https://stackoverflow.com/a/70413065
*/

module.exports = function(app) {
  app.use(
    createProxyMiddleware({
      target: 'http://localhost:5000',
      changeOrigin: true,
      pathFilter: ['/api', '/auth']
    })
  );
};

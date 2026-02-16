# Random notes for now. Cleanup later.

## Configure MCP Server(s)

Configure mcp servers like this:

```
$ claude mcp add jenner-core-mcp --transport http "http://localhost:8088/mcp"
```

Note that this is for a locally running mcp server. We want to run them in some remote service, at least in AKS, but that's future.

Note that all attempts to get claude code to configure itself correctly with mcp services failed.
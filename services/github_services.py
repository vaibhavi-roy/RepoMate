from integrations.github_client import GitHubClient

async def _run(method, *args, **kwargs):
    client = GitHubClient()
    try:
        return await method(client, *args, **kwargs)
    finally:
        await client.close()

async def list_repositories():
    async def work(c):
        rows = await c.list_repositories()
        return [{"name": x["full_name"], "description": x.get("description"),
                 "url": x["html_url"], "updated_at": x["updated_at"],
                 "private": x["private"]} for x in rows]
    return await _run(work)

async def repository_info(owner, repo):
    async def work(c):
        x = await c.get_repository(owner, repo)
        return {"name": x["full_name"], "description": x.get("description"),
                "stars": x["stargazers_count"], "forks": x["forks_count"],
                "language": x.get("language"), "open_issues": x["open_issues_count"],
            "default_branch": x["default_branch"], "url": x["html_url"],
            "created_at": x.get("created_at"), "updated_at": x.get("updated_at"),
            "pushed_at": x.get("pushed_at")}
    return await _run(work)

async def repository_files(owner, repo):
    async def work(c):
        tree = await c.get_repository_tree(owner, repo)
        return [{"path": item["path"], "type": item["type"]}
                for item in tree if item.get("type") in ("blob", "tree")]
    return await _run(work)

async def search_repositories(query):
    async def work(c):
        result = await c.search_repositories(query)
        return [{"name": x["full_name"], "description": x.get("description"),
                 "stars": x["stargazers_count"], "language": x.get("language"),
                 "url": x["html_url"]} for x in result["items"]]
    return await _run(work)

async def commits(owner, repo, per_page=5):
    async def work(c):
        rows = await c.get_commits(owner, repo, per_page)
        return [{"sha": x["sha"][:7], "message": x["commit"]["message"],
                 "author": (x["commit"].get("author") or {}).get("name"),
                 "date": (x["commit"].get("author") or {}).get("date"),
                 "url": x["html_url"]} for x in rows]
    return await _run(work)

async def commit_count(owner, repo):
    async def work(c):
        return await c.get_commit_count(owner, repo)
    return await _run(work)

async def issues(owner, repo, per_page=30):
    async def work(c):
        rows = await c.get_issues(owner, repo, per_page)
        return [{"number": x["number"], "title": x["title"], "url": x["html_url"],
                 "labels": [label["name"] for label in x.get("labels", [])]}
                for x in rows if "pull_request" not in x]
    return await _run(work)

async def pull_requests(owner, repo, per_page=20):
    async def work(c):
        rows = await c.list_pull_requests(owner, repo, per_page)
        return [{"number": x["number"], "title": x["title"],
                 "author": x["user"]["login"], "url": x["html_url"],
                 "created_at": x["created_at"]} for x in rows]
    return await _run(work)

async def open_pull_request_count(owner, repo):
    async def work(c):
        return await c.get_open_pull_request_count(owner, repo)
    return await _run(work)

async def pull_request_details(owner, repo, number):
    async def work(c):
        pr = await c.get_pull_request(owner, repo, number)
        rows = await c.get_pull_request_files(owner, repo, number)
        return {"number": pr["number"], "title": pr["title"], "body": pr.get("body"),
                "state": pr["state"], "url": pr["html_url"],
                "changed_files": [{"filename": f["filename"], "status": f["status"],
                    "additions": f["additions"], "deletions": f["deletions"],
                    "patch": f.get("patch", "")[:3000]} for f in rows]}
    return await _run(work)

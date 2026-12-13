# kie.ai API - quick reference

kie.ai is an API gateway for image, video and music models. All models use one asynchronous API: create a task, then poll it until it is finished.

Official docs: https://docs.kie.ai/

## Key

- The API key is in a `.env` file as `KIE_API_KEY=...`. Look for `.env` in the current folder first, then in the parent folders (search upward).
- Never print the key, never commit it, never put it into the final app or into any file other than `.env`. Make sure `.env` is in `.gitignore`.

## Base

```
Base URL:  https://api.kie.ai
Header:    Authorization: Bearer <KIE_API_KEY>
Header:    Content-Type: application/json
Rate limit: up to 20 new tasks per 10 seconds (HTTP 429 above that)
```

## 1. Create a task

```
POST https://api.kie.ai/api/v1/jobs/createTask
```

```json
{
  "model": "gpt-image-2-5-flare-text-to-image",
  "input": {
    "prompt": "....",
    "aspect_ratio": "1:1",
    "resolution": "1K",
    "background": "transparent"
  }
}
```

Response:

```json
{ "code": 200, "msg": "success", "data": { "taskId": "task_google_1765178615729" } }
```

`200` only means the task was **created**, not finished. `callBackUrl` is optional; polling is fine.

## 2. Poll the task

```
GET https://api.kie.ai/api/v1/jobs/recordInfo?taskId=<taskId>
```

`data.state` is one of: `waiting`, `queuing`, `generating`, `success`, `fail`.

On `success`, `data.resultJson` is a **JSON string**. Parse it; the files are in `resultUrls`:

```json
{
  "data": {
    "state": "success",
    "resultJson": "{\"resultUrls\":[\"https://.../image.png\"]}",
    "creditsConsumed": 8,
    "failMsg": ""
  }
}
```

On `fail`, read `failCode` and `failMsg`. Poll every 3-5 seconds. Result URLs are temporary: download the files right away.

## 3. Image model: GPT Image 2.5 Flare

Use these two models for all images.

### Text to image: `gpt-image-2-5-flare-text-to-image`

```json
{
  "model": "gpt-image-2-5-flare-text-to-image",
  "input": {
    "prompt": "....",
    "aspect_ratio": "1:1",
    "resolution": "1K",
    "background": "transparent"
  }
}
```

| input field | values |
|---|---|
| `prompt` | text, required |
| `aspect_ratio` | `auto`, `1:1`, `3:2`, `2:3`, `4:3`, `3:4`, `16:9`, `9:16`, `21:9`, `27:16`, `16:27`, `9:8`, `8:9` |
| `resolution` | `1K`, `2K`, `4K` |
| `background` | `transparent`, `opaque`, `auto` |

### Image to image / keep the same character: `gpt-image-2-5-flare-image-to-image`

Same fields plus:

| input field | values |
|---|---|
| `input_urls` | array of up to 16 **public** image URLs (your reference images) |

Use it to generate new poses of the same character from a reference image.

`background: "transparent"` should return a PNG with alpha. Always check the result: if the edges are dirty or the background is not fully transparent, clean it up yourself.

## 4. Upload a local file (to get a public URL for `input_urls`)

```
POST https://api.kie.ai/api/file-base64-upload
```

```json
{
  "base64Data": "data:image/png;base64,iVBORw0KGgo...",
  "uploadPath": "images/refs",
  "fileName": "reference.png"
}
```

Response: `data.downloadUrl` is the public URL to put into `input_urls`. Uploaded files are temporary (deleted after about 3 days).

If this path returns 404, try `https://api.kie.ai/api/v1/file-base64-upload` with the same body.

## 5. Remaining credits

```
GET https://api.kie.ai/api/v1/chat/credit      -> { "code": 200, "data": <credits> }
```

Use it before and after generation to see how much was spent.

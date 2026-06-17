# MiMo API Reference

Configuration, limits, and troubleshooting for MiMo v2.5 multimodal analysis.

## API Basics

**Endpoint**: `${MIMO_BASE_URL}/v1/chat/completions`
**Model**: `mimo-v2.5`
**Authentication**: `Authorization: Bearer ${MIMO_API_KEY}`

## Limits

| Parameter | Limit | Notes |
|-----------|-------|-------|
| Context window | 1M tokens | ~1,048,576 tokens input |
| Max output | 131,072 tokens | Set via `max_completion_tokens` |
| Video via `video_url` | **≤300MB** | File must be publicly accessible |
| Video via base64 | **≤50MB** | Inline `data:video/mp4;base64,...` |
| Request timeout | Variable | Typically 90-180s per chunk |

## Pricing (as of 2026)

- **Input**: $0.14 per 1M tokens
- **Output**: $0.28 per 1M tokens

**Example cost** (14-lecture course, 210 chunks):
- ~24M input + 1M output → ~$3.70 total

## Video Delivery Modes

### Mode 1: Public-host (video_url)

**When to use**: You have a static file host (Caddy/nginx/S3/CDN).

**Advantages**:
- Larger chunks (800s, ~13min) → fewer API calls
- Lower total cost (~3x fewer calls than base64)

**Requirements**:
- Set `MIMO_PUBLIC_BASE` (e.g., `https://example.com/videos`)
- Set `MIMO_UPLOAD_CMD` (e.g., `rsync -az {src} user@host:/var/www/{dst}`)
- Host must serve files publicly (no auth required by MiMo)

**Message format**:
```json
{
  "role": "user",
  "content": [
    {
      "type": "video_url",
      "video_url": {
        "url": "https://example.com/videos/lesson-01/part000.mp4"
      },
      "fps": 1,
      "media_resolution": "default"
    },
    {"type": "text", "text": "extraction prompt..."}
  ]
}
```

**Parameters**:
- `fps`: Frames per second to sample (1 = 1 frame/sec, good for lectures)
- `media_resolution`: `"default"` or `"high"` (default is sufficient)

### Mode 2: Base64 inline

**When to use**: No hosting infrastructure available.

**Advantages**:
- Zero infrastructure
- Simpler setup

**Disadvantages**:
- Smaller chunks (120s, ~2min) → ~7x more API calls
- Higher total cost
- 50MB cap means longer lectures need many chunks

**Message format**:
```json
{
  "role": "user",
  "content": [
    {
      "type": "video_url",
      "video_url": {
        "url": "data:video/mp4;base64,AAAIGZ0eXBpc29tAAACAGlzb21pc28y..."
      }
    },
    {"type": "text", "text": "extraction prompt..."}
  ]
}
```

## Truncation Handling

MiMo v2.5 may return `finish_reason: "length"` if output reaches `max_completion_tokens`. Handle via continuation:

```python
messages = [system, user]
parts = []
for round in range(4):  # max 4 rounds
    response = api_call(messages)
    content = response['choices'][0]['message']['content']
    finish = response['choices'][0]['finish_reason']
    parts.append(content)
    
    if finish != "length":
        break
    
    # Continue
    messages.append({"role": "assistant", "content": content})
    messages.append({"role": "user", "content": "继续（从上次停下的字符位置直接续写）"})

full_output = "".join(parts)
```

In practice, most lecture chunks finish in 1 round. Truncation is rare unless the chunk is extremely dense.

## Common Errors

### "Invalid token"
- **Cause**: Using `api-key` header instead of `Authorization: Bearer`
- **Fix**: Ensure header is `Authorization: Bearer ${MIMO_API_KEY}`

### 401 Unauthorized
- **Cause**: API key expired or incorrect
- **Fix**: Verify key in `.env`, test with `curl`:
  ```bash
  curl -H "Authorization: Bearer $MIMO_API_KEY" \
       $MIMO_BASE_URL/v1/models
  ```

### Video >300MB (public-host mode)
- **Cause**: Chunk size too large
- **Fix**: Re-segment with smaller chunks (edit `segment.sh`, reduce `CHUNK_LEN`)

### Video >50MB (base64 mode)
- **Cause**: Chunk size too large for base64
- **Fix**: Already set to 120s by default; if still over, reduce further to 90s

### Connection timeout
- **Cause**: Video processing takes longer than default timeout
- **Fix**: Increase timeout in `analyze.py` (default 1500s should suffice)

### Empty output for non-empty video
- **Transient MiMo issue**: Retry that specific chunk
- **Persistent**: Check video is valid (play it locally with ffplay/VLC)

## Testing

Verify MiMo API connectivity:

```bash
source .env
curl -X POST $MIMO_BASE_URL/v1/chat/completions \
  -H "Authorization: Bearer $MIMO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "mimo-v2.5",
    "messages": [
      {"role": "user", "content": "Hello"}
    ]
  }'
```

Expected: JSON response with `choices[0].message.content`.

## Hosting Setup Examples

### Example 1: rsync to remote nginx

```bash
# .env
MIMO_PUBLIC_BASE=https://files.example.com/courses
MIMO_UPLOAD_CMD=rsync -az {src} user@example.com:/var/www/courses/{dst}
```

**Server setup** (nginx):
```nginx
server {
    listen 443 ssl;
    server_name files.example.com;
    
    location /courses/ {
        alias /var/www/courses/;
        autoindex off;
    }
}
```

### Example 2: AWS S3

```bash
# .env
MIMO_PUBLIC_BASE=https://my-bucket.s3.amazonaws.com/courses
MIMO_UPLOAD_CMD=aws s3 cp {src} s3://my-bucket/courses/{dst} --acl public-read
```

### Example 3: Caddy (like this session)

```bash
# .env
MIMO_PUBLIC_BASE=https://host.example.com/_data
MIMO_UPLOAD_CMD=rsync -az -e 'ssh -o ProxyCommand="socat - SOCKS5:127.0.0.1:%h:%p,socksport=10808"' {src} user@host:/opt/data/{dst}
```

**Caddy config**:
```caddyfile
host.example.com {
    handle_path /_data/* {
        file_server {
            root /opt/data
        }
    }
}
```

## Cost Optimization

**Public-host mode** is ~3x cheaper due to fewer API calls:
- 800s chunks → ~16 chunks per 3.5hr lecture
- vs 120s base64 → ~105 chunks per 3.5hr lecture

For a 14-lecture course:
- Public-host: ~$3.70
- Base64: ~$11

**Tradeoff**: Public-host requires server setup (one-time), base64 is instant but more expensive.

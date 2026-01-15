def get_highest_res_image(srcset: str):
    if not srcset:
        return None

    candidates = []
    for part in srcset.split(','):
        url_and_scale = part.strip().split(' ')
        if len(url_and_scale) != 2:
            continue
        url, scale = url_and_scale
        scale = scale.replace('x', '')
        try:
            scale = float(scale)
        except ValueError:
            continue
        candidates.append((scale, url))

    if not candidates:
        return None

    # 取倍率最大的
    return max(candidates, key=lambda x: x[0])[1]

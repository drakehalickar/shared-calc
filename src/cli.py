def main():
    data = sys.stdin.buffer.read(16385)
    try:
        if len(data) > 16384:
            raise ValueError("Input exceeds 16384 bytes")
        try:
            request = json.loads(data.decode("utf-8-sig"), object_pairs_hook=distinct,
                                 parse_float=reject, parse_constant=reject)
        except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError):
            raise ValueError("Invalid UTF-8 JSON, duplicate key or unsupported number") from None
        result = dispatch(request)
    except (ValueError, ArithmeticError, RecursionError):
        # Never echo the original input or Python exception details.
        print('{"error":"Invalid or unsupported input. Check syntax, bounds and units."}')
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())

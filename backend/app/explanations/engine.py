def explain_route(result, objective="fastest"):
    if not result:
        return "لم يتم العثور على مسار متاح."
    if objective == "budget":
        reason = "تم اختيار مسار لا يتجاوز الميزانية المحددة."
    elif objective in ("cheapest", "fare"):
        reason = "تم اختيار المسار وفق تكلفة الأجرة المحسوبة."
    elif objective == "balanced":
        reason = "تم اختيار المسار وفق الموازنة بين الوقت والتكلفة."
    elif objective == "minimum_transfers":
        reason = "تم اختيار المسار حسب عدد التبديلات."
    elif objective == "custom":
        reason = "تم اختيار المسار حسب الأوزان المحددة."
    else:
        reason = "تم اختيار المسار وفق أقل زمن للرحلة شاملًا الانتظار."
    fare = result.get("fare")
    fare_text = f"{fare:.2f} جنيه" if fare is not None else "غير متاحة"
    return (f"{reason} الزمن الإجمالي: {result.get('total_time', 0):.1f} دقيقة. "
            f"الأجرة: {fare_text}. عدد التبديلات: {result.get('transfers', 0)}.")

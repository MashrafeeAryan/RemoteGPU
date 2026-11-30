import cudf


def main():
    orders = cudf.DataFrame({
        "customer": [1, 1, 2, 2, 3, 3],
        "amount": [14, 7, 21, 32, 28, 4],
    })
    customers = cudf.DataFrame({
        "customer": [1, 2, 3],
        "region": ["North", "North", "South"],
    })
    selected = orders[orders["amount"] >= 10]
    labeled = selected.merge(customers, on="customer")
    totals = labeled.groupby("region")["amount"].sum().sort_index()
    print(totals)


if __name__ == "__main__":
    main()

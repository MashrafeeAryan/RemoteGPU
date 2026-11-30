import argparse

import torch
from torch import nn


def main():
    parser = argparse.ArgumentParser(description="Train a regression model on a CUDA GPU.")
    parser.add_argument("--steps", type=int, default=100)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps must be positive")

    torch.manual_seed(37)
    inputs = torch.randn(1024, 16).to("cuda")
    targets = inputs[:, :1] * 2 - inputs[:, 1:2]
    model = nn.Sequential(nn.Linear(16, 64), nn.ReLU(), nn.Linear(64, 1)).to("cuda")
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    model.train()
    for step in range(args.steps):
        optimizer.zero_grad(set_to_none=True)
        loss = nn.functional.mse_loss(model(inputs), targets)
        loss.backward()
        optimizer.step()
        if step == 0 or (step + 1) % 25 == 0 or step + 1 == args.steps:
            print(f"Step {step + 1}: loss {loss.item():.5f}", flush=True)

    model.eval()
    with torch.no_grad():
        predictions = model(inputs[:4]).cpu().flatten().tolist()
    print("Predictions:", predictions)


if __name__ == "__main__":
    main()

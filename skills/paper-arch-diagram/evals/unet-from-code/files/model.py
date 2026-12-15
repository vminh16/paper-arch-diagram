import torch
import torch.nn as nn
import torch.nn.functional as F


class ConvBNAct(nn.Sequential):
    def __init__(self, cin, cout, k=3, s=1):
        super().__init__(nn.Conv2d(cin, cout, k, s, k // 2, bias=False), nn.BatchNorm2d(cout), nn.GELU())


class ResBlock(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.conv1 = ConvBNAct(c, c)
        self.conv2 = nn.Sequential(nn.Conv2d(c, c, 3, 1, 1, bias=False), nn.BatchNorm2d(c))

    def forward(self, x):
        return F.gelu(x + self.conv2(self.conv1(x)))


class AttentionGate(nn.Module):
    """Gates the skip feature with the decoder signal (Attention U-Net)."""
    def __init__(self, c_skip, c_gate, c_mid):
        super().__init__()
        self.w_x = nn.Conv2d(c_skip, c_mid, 1)
        self.w_g = nn.Conv2d(c_gate, c_mid, 1)
        self.psi = nn.Conv2d(c_mid, 1, 1)

    def forward(self, x, g):
        a = torch.sigmoid(self.psi(F.relu(self.w_x(x) + self.w_g(g))))
        return x * a


class Down(nn.Module):
    def __init__(self, cin, cout, n_res):
        super().__init__()
        self.down = ConvBNAct(cin, cout, k=3, s=2)
        self.blocks = nn.Sequential(*[ResBlock(cout) for _ in range(n_res)])

    def forward(self, x):
        return self.blocks(self.down(x))


class Up(nn.Module):
    def __init__(self, cin, cskip, cout):
        super().__init__()
        self.up = nn.ConvTranspose2d(cin, cout, 2, 2)
        self.gate = AttentionGate(cskip, cout, cout // 2)
        self.fuse = ConvBNAct(cout + cskip, cout)
        self.res = ResBlock(cout)

    def forward(self, x, skip):
        x = self.up(x)
        skip = self.gate(skip, x)
        return self.res(self.fuse(torch.cat([x, skip], dim=1)))


class GatedResUNet(nn.Module):
    def __init__(self, in_ch=3, n_classes=19, widths=(32, 64, 128, 256), n_res=(1, 2, 2, 4)):
        super().__init__()
        self.stem = ConvBNAct(in_ch, widths[0])
        self.enc = nn.ModuleList()
        c = widths[0]
        for w, n in zip(widths[1:], n_res[1:]):
            self.enc.append(Down(c, w, n))
            c = w
        self.bottleneck = nn.Sequential(*[ResBlock(c) for _ in range(n_res[-1])])
        self.dec = nn.ModuleList()
        for skip_w in reversed(widths[:-1]):
            self.dec.append(Up(c, skip_w, skip_w))
            c = skip_w
        self.head = nn.Conv2d(c, n_classes, 1)
        self.aux_head = nn.Conv2d(widths[-1], n_classes, 1)  # deep supervision on the bottleneck

    def forward(self, x):
        skips = [self.stem(x)]
        for down in self.enc:
            skips.append(down(skips[-1]))
        x = self.bottleneck(skips.pop())
        aux = self.aux_head(x)
        for up in self.dec:
            x = up(x, skips.pop())
        return self.head(x), aux

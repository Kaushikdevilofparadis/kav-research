from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization as s
pairs = {
 "7.1 TEST 1":("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60","d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"),
 "7.1 TEST 2":("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb","3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"),
 "7.1 TEST 3":("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7","fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025"),
 "7.1 TEST 1024":("f5e5767cf153319517630f226876b86c8160cc583bc013744c6bf255f5cc0ee5","278117fc144c72340f67d0f2316e8386ceffbf2b2428c9c51fef7c597f1d426e"),
 "7.1 TEST SHA(abc)":("833fe62409237b9d62ec77587520911e9a759cec1d19755b7da901b96dca3d42","ec172b93ad5e563bf4932c70e1245034c35467ef2efd4d64ebf819683467e2bf"),
 "7.2 ctx foo/bar/foo2":("0305334e381af78f141cb666f6199f57bc3495335a256a95bd2a55bf546663f6","dfc9425e4f968f7f0c29f0259cf5f9aed6851c2bb4ad8bfb860cfee0ab248292"),
 "7.2 ctx foo3":("ab9c2853ce297ddab85c993b3ae14bcad39b2c682beabc27d6d4eb20711d6560","0f1d1274943b91415889152e893d80e93275a1fc0b65fd71b4b0dda10ad7d772"),
}
for k,(sk,pk) in pairs.items():
    d = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(sk)).public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw).hex()
    print(k, d==pk, d)

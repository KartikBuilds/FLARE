// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: payable contract whose only logic is delegatecall to an immutable library address.
contract ImmutableLibWallet {
    address immutable LIB;
    constructor(address l) { LIB = l; }
    receive() external payable {}
    function execute(bytes calldata data) external payable {
        (bool ok, ) = LIB.delegatecall(data);
        require(ok);
    }
}

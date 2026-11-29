// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: logic address set only in the constructor; no way to replace it.
contract FixedLogicWallet {
    address public logic;
    constructor(address l) { logic = l; }
    fallback() external payable {
        (bool ok, ) = logic.delegatecall(msg.data);
        require(ok);
    }
    receive() external payable {}
}

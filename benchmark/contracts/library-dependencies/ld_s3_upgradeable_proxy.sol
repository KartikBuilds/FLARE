// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: implementation can be replaced by the admin through the proxy's own code.
contract UpgradeableProxy {
    address public admin;
    address public logic;
    constructor(address l) { admin = msg.sender; logic = l; }
    function upgradeTo(address n) external { require(msg.sender == admin); logic = n; }
    receive() external payable {}
    fallback() external payable {
        (bool ok, ) = logic.delegatecall(msg.data);
        require(ok);
    }
}

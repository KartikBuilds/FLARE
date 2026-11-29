// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: payable function forwards the ETH in the same call.
contract Forwarder {
    address payable public treasury;
    constructor(address payable t) { treasury = t; }
    function pay() external payable {
        (bool ok, ) = treasury.call{value: msg.value}("");
        require(ok);
    }
}

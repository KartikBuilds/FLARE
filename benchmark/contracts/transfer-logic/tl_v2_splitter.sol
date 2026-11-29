// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: fixed payee set once; the only payout is send(), no way to change the payee.
contract Splitter {
    address payable public payee;
    constructor(address payable p) { payee = p; }
    receive() external payable {}
    function payout() external { require(payee.send(address(this).balance)); }
}

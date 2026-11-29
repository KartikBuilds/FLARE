// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract Settable {
    address payable public beneficiary;
    constructor() { beneficiary = payable(msg.sender); }
    receive() external payable {}
    function setBeneficiary(address payable b) external { require(msg.sender == beneficiary); beneficiary = b; }
    function pay() external { beneficiary.transfer(address(this).balance); }
}
